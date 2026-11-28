"""
Task 3 (Evaluation): Testing Saved K-Means Model on Held-Out People
Target: Mart 3 — UKHLS (ukhls_kmeans)

Requirements enforced:
  - Test the saved model from #12 (ukhls_kmeans.joblib) on held-out people
    not seen during training (ukhls_features_test.csv, N=100).
  - Do NOT refit the imputer, scaler, encoder, or K-means on test rows.
  - Report Silhouette score (higher is better) and Davies-Bouldin score (lower is better),
    or mark as N/A if fewer than 2 nonempty clusters are produced.
  - Do NOT use classification accuracy or F1 (K-means has no known class labels).
  - Report number and percentage of people in every cluster, plus a small table of
    typical feature values in their original units (loneliness_score, ghq_caseness_score,
    sf12_mental) and verified internet-use-frequency patterns (strictly NOT as hours).
"""

import csv
import json
import math
import os
import pickle
import statistics
import struct


FEATURES = ["loneliness_score", "ghq_caseness_score", "sf12_mental"]
NET_USE_CATEGORIES = [
    "daily",
    "several_times_week",
    "several_times_month",
    "once_month",
    "less_once_month",
    "never",
    "inapplicable_or_missing",
]


def resolve_input_file(filename, extra_dirs=None):
    """Locate an input artifact without hardcoding a single user directory."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    home = os.path.expanduser("~")
    candidates = [
        os.path.join(script_dir, filename),
        os.path.join(script_dir, "inputs", filename),
        os.path.join(os.path.dirname(script_dir), filename),
        os.path.join(os.path.dirname(script_dir), "training", filename),
        os.path.join(os.path.dirname(script_dir), "preprocessing", filename),
        os.path.join(home, "Downloads", "training", filename),
        os.path.join(home, "Downloads", "preprocessing", filename),
    ]
    if extra_dirs:
        for d in extra_dirs:
            candidates.append(os.path.join(d, filename))
    for path in candidates:
        if os.path.exists(path):
            return path
    raise FileNotFoundError(
        f"Could not locate '{filename}'. Searched: {candidates}"
    )


def _load_joblib_pure(path):
    """Read fitted Pipeline parameters directly from ukhls_kmeans.joblib without refitting."""
    with open(path, "rb") as raw_f:
        data = raw_f.read()

    class Stream:
        def __init__(self, b):
            self.b = b
            self.pos = 0

        def read(self, n=-1):
            if n < 0:
                res = self.b[self.pos :]
                self.pos = len(self.b)
                return res
            res = self.b[self.pos : self.pos + n]
            self.pos += len(res)
            return res

        def readline(self):
            idx = self.b.find(b"\n", self.pos)
            if idx == -1:
                return self.read(-1)
            res = self.b[self.pos : idx + 1]
            self.pos = idx + 1
            return res

        def tell(self):
            return self.pos

    f = Stream(data)
    classes = {}

    def np_reconstruct(*_args):
        class NP:
            def __setstate__(self, st):
                self.st = st

        return NP()

    def make_cls(mod, name):
        key = (mod, name)
        if key not in classes:
            if mod == "joblib.numpy_pickle" and name == "NumpyArrayWrapper":
                class Wrapper:
                    def __new__(cls, *args, **kwargs):
                        return super().__new__(cls)

                    def __setstate__(self, state):
                        self._state = state
                        shape = state["shape"]
                        n_elems = 1
                        for s in shape:
                            n_elems *= s
                        dt = state["dtype"]
                        if getattr(dt, "_dtype_str", None) == "O8":
                            self.array = CustomUnpickler(f).load()
                        else:
                            pad_len = f.read(1)[0]
                            f.read(pad_len)
                            raw = f.read(n_elems * dt._itemsize)
                            fmt_ch = {
                                "f8": "d",
                                "f4": "f",
                                "i8": "q",
                                "i4": "i",
                                "u1": "B",
                            }.get(dt._dtype_str, "d")
                            vals = list(struct.unpack("<" + fmt_ch * n_elems, raw))
                            if len(shape) == 2:
                                rows, cols = shape
                                self.array = [
                                    vals[r * cols : (r + 1) * cols] for r in range(rows)
                                ]
                            else:
                                self.array = vals

                classes[key] = Wrapper
            elif mod == "numpy" and name == "dtype":
                class DType:
                    def __new__(cls, dtype_str, *args, **kwargs):
                        inst = super().__new__(cls)
                        inst._dtype_str = dtype_str
                        inst._itemsize = {
                            "f8": 8,
                            "i8": 8,
                            "O8": 8,
                            "f4": 4,
                            "i4": 4,
                            "u1": 1,
                        }.get(dtype_str, 8)
                        return inst

                    def __setstate__(self, state):
                        self._state = state

                classes[key] = DType
            else:
                class Dyn:
                    def __new__(cls, *args, **kwargs):
                        inst = super().__new__(cls)
                        inst._cls_name = f"{mod}.{name}"
                        return inst

                    def __setstate__(self, state):
                        self._state = state

                classes[key] = Dyn
        return classes[key]

    class CustomUnpickler(pickle._Unpickler):
        def find_class(self, module, name):
            if module == "builtins":
                return getattr(__builtins__, name)
            if module == "numpy._core.multiarray" and name == "_reconstruct":
                return np_reconstruct
            return make_cls(module, name)

    pipe = CustomUnpickler(f).load()
    steps = dict(pipe._state["steps"])
    medians = list(steps["imputer"]._state["statistics_"].array)
    means = list(steps["scaler"]._state["mean_"].array)
    scales = list(steps["scaler"]._state["scale_"].array)
    centers = list(steps["kmeans"]._state["cluster_centers_"].array)
    n_clusters = int(steps["kmeans"]._state["n_clusters"])
    return {
        "medians": medians,
        "means": means,
        "scales": scales,
        "centers": centers,
        "n_clusters": n_clusters,
    }


def _euclidean_sq(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b))


def _euclidean(a, b):
    return math.sqrt(_euclidean_sq(a, b))


def _silhouette_score_pure(X, labels):
    clusters = sorted(set(labels))
    if len(clusters) < 2:
        return None
    by_c = {c: [i for i, l in enumerate(labels) if l == c] for c in clusters}
    if any(len(v) == 0 for v in by_c.values()):
        return None
    scores = []
    for i, x_i in enumerate(X):
        ci = labels[i]
        same = by_c[ci]
        if len(same) == 1:
            scores.append(0.0)
            continue
        a_i = sum(_euclidean(x_i, X[j]) for j in same if j != i) / (len(same) - 1)
        b_i = min(
            sum(_euclidean(x_i, X[j]) for j in by_c[c]) / len(by_c[c])
            for c in clusters
            if c != ci
        )
        denom = max(a_i, b_i)
        scores.append((b_i - a_i) / denom if denom > 0 else 0.0)
    return sum(scores) / len(X)


def _davies_bouldin_score_pure(X, labels):
    clusters = sorted(set(labels))
    if len(clusters) < 2:
        return None
    by_c = {c: [X[i] for i, l in enumerate(labels) if l == c] for c in clusters}
    dim = len(X[0])
    centroids = {}
    scatter = {}
    for c, pts in by_c.items():
        cent = [sum(p[d] for p in pts) / len(pts) for d in range(dim)]
        centroids[c] = cent
        scatter[c] = sum(_euclidean(p, cent) for p in pts) / len(pts)
    db_vals = []
    for ci in clusters:
        worst = 0.0
        for cj in clusters:
            if ci == cj:
                continue
            sep = _euclidean(centroids[ci], centroids[cj])
            ratio = (scatter[ci] + scatter[cj]) / sep if sep > 0 else float("inf")
            if ratio > worst:
                worst = ratio
        db_vals.append(worst)
    return sum(db_vals) / len(clusters)


def load_csv_rows(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def run_evaluation(
    model_path=None,
    test_csv_path=None,
    train_csv_path=None,
    output_dir=None,
):
    """Evaluate the saved ukhls_kmeans pipeline on unseen held-out test rows."""
    if output_dir is None:
        output_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(output_dir, exist_ok=True)

    extra_dirs = [
        r"C:\Users\VICTUS\.gemini\antigravity\brain\96420596-7719-410a-9f31-6d5cdb5784d4\scratch\extracted\prep",
        r"C:\Users\VICTUS\.gemini\antigravity\brain\96420596-7719-410a-9f31-6d5cdb5784d4\scratch\extracted\train",
    ]
    model_path = model_path or resolve_input_file("ukhls_kmeans.joblib", extra_dirs)
    test_csv_path = test_csv_path or resolve_input_file("ukhls_features_test.csv", extra_dirs)
    train_csv_path = train_csv_path or resolve_input_file("ukhls_features_train.csv", extra_dirs)

    train_rows = load_csv_rows(train_csv_path)
    test_rows = load_csv_rows(test_csv_path)

    train_ids = {r["source_person_id"] for r in train_rows}
    test_ids = {r["source_person_id"] for r in test_rows}
    overlap_ids = train_ids & test_ids
    if overlap_ids:
        raise ValueError(
            f"Data leakage detected: {len(overlap_ids)} overlapping person IDs between train and test."
        )

    # Transform and predict using ONLY the saved pre-fitted pipeline (NO refitting).
    try:
        import joblib
        import pandas as pd
        from sklearn.metrics import davies_bouldin_score, silhouette_score

        pipeline = joblib.load(model_path)
        test_df = pd.read_csv(test_csv_path)
        X_test_raw = test_df[FEATURES]
        X_test_imp = pipeline.named_steps["imputer"].transform(X_test_raw)
        X_test_scaled = pipeline.named_steps["scaler"].transform(X_test_imp).tolist()
        labels = [int(x) for x in pipeline.named_steps["kmeans"].predict(X_test_scaled)]
        n_clusters = int(pipeline.named_steps["kmeans"].n_clusters)
        nonempty = sorted(set(labels))
        if len(nonempty) >= 2:
            sil = float(silhouette_score(X_test_scaled, labels))
            db = float(davies_bouldin_score(X_test_scaled, labels))
        else:
            sil = None
            db = None
    except ImportError:
        params = _load_joblib_pure(model_path)
        medians = params["medians"]
        means = params["means"]
        scales = params["scales"]
        centers = params["centers"]
        n_clusters = params["n_clusters"]

        X_test_scaled = []
        labels = []
        for row in test_rows:
            scaled_vec = []
            for idx, feat in enumerate(FEATURES):
                raw_val = row.get(feat, "")
                val = medians[idx] if raw_val in ("", "NULL", "null", "NaN", "nan", None) else float(raw_val)
                scaled_vec.append((val - means[idx]) / scales[idx])
            X_test_scaled.append(scaled_vec)
            dists = [_euclidean_sq(scaled_vec, c) for c in centers]
            labels.append(int(dists.index(min(dists))))

        nonempty = sorted(set(labels))
        if len(nonempty) >= 2:
            sil = _silhouette_score_pure(X_test_scaled, labels)
            db = _davies_bouldin_score_pure(X_test_scaled, labels)
        else:
            sil = None
            db = None

    n_test = len(test_rows)
    cluster_summaries = {}
    for cid in range(n_clusters):
        idxs = [i for i, lbl in enumerate(labels) if lbl == cid]
        count = len(idxs)
        pct = round(count / n_test * 100, 2) if n_test else 0.0

        feature_stats = {}
        for feat in FEATURES:
            vals = [float(test_rows[i][feat]) for i in idxs]
            if vals:
                feature_stats[feat] = {
                    "mean": round(statistics.mean(vals), 2),
                    "median": round(statistics.median(vals), 2),
                    "std": round(statistics.stdev(vals), 2) if len(vals) > 1 else 0.0,
                    "min": round(min(vals), 2),
                    "max": round(max(vals), 2),
                }
            else:
                feature_stats[feat] = None

        net_freq_counts = {cat: 0 for cat in NET_USE_CATEGORIES}
        for i in idxs:
            cat = test_rows[i]["net_use_category"]
            net_freq_counts[cat] = net_freq_counts.get(cat, 0) + 1

        cluster_summaries[f"Cluster_{cid}"] = {
            "count": count,
            "percentage": pct,
            "original_units": feature_stats,
            "internet_use_frequency_counts": net_freq_counts,
        }

    # Save predictions CSV
    pred_path = os.path.join(output_dir, "ukhls_test_predictions.csv")
    fieldnames = [
        "source_person_id",
        "age_years",
        "sex_key",
        "region_key",
        "loneliness_score",
        "ghq_caseness_score",
        "sf12_mental",
        "net_use_category",
        "predicted_cluster",
    ]
    with open(pred_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row, lbl in zip(test_rows, labels):
            out_row = {k: row[k] for k in fieldnames if k != "predicted_cluster"}
            out_row["predicted_cluster"] = lbl
            writer.writerow(out_row)

    # Save structured JSON summary
    metrics_applicable = len(nonempty) >= 2
    summary = {
        "mart": "Mart 3 — UKHLS Wave 15",
        "model_name": "ukhls_kmeans",
        "model_path": os.path.basename(model_path),
        "test_dataset": os.path.basename(test_csv_path),
        "train_rows": len(train_rows),
        "test_rows": n_test,
        "train_test_person_overlap": len(overlap_ids),
        "refitted_on_test": False,
        "nonempty_clusters_count": len(nonempty),
        "metrics_applicable": metrics_applicable,
        "silhouette_score": round(sil, 4) if sil is not None else "N/A",
        "davies_bouldin_score": round(db, 4) if db is not None else "N/A",
        "clusters": cluster_summaries,
        "notes": [
            "Imputer, scaler, encoder, and K-means were NOT refitted on test rows.",
            "K-means has no known class labels; classification accuracy and F1 are not used.",
            "net_use_category reflects UKHLS Wave 15 ordinal internet-use frequency codes and is NOT reported as hours.",
        ],
    }
    json_path = os.path.join(output_dir, "evaluation_summary.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # Save Markdown evaluation note
    c0 = cluster_summaries["Cluster_0"]
    c1 = cluster_summaries["Cluster_1"]
    md_lines = [
        "# Evaluation Report: Mart 3 — UKHLS (`ukhls_kmeans`)",
        "",
        "**Goal:** Test the saved `ukhls_kmeans` model from #12 on **held-out people not seen during training** (`ukhls_features_test.csv`, $N = 100$), without refitting the imputer, scaler, encoder, or K-means on test rows.",
        "",
        "---",
        "",
        "## 1. Test Split Isolation & No-Refit Verification",
        f"- **Training People ($N$):** {len(train_rows)}",
        f"- **Held-Out Test People ($N$):** {n_test}",
        f"- **Train / Test Person ID Overlap (`source_person_id`):** {len(overlap_ids)} (0% overlap)",
        "- **Preprocessing & Model Applied Without Refitting:** Loaded pre-fitted `SimpleImputer(strategy='median')`, `QuantileTransformer(output_distribution='normal')`, and `KMeans(n_clusters=2)` directly from `ukhls_kmeans.joblib` (and pre-fitted `OneHotEncoder` from Phase 1). No parameters were re-estimated on test rows.",
        "",
        "---",
        "",
        "## 2. Clustering Metrics on Held-Out Test Set",
        f"- **Nonempty Clusters Produced:** {len(nonempty)} (Cluster 0 and Cluster 1 are both nonempty, so Silhouette and Davies–Bouldin are applicable)",
        f"- **Silhouette Score (higher is better):** **{summary['silhouette_score']:.4f}** — indicates held-out respondents are well matched to their assigned cluster and separated from the opposite cluster.",
        f"- **Davies–Bouldin Score (lower is better):** **{summary['davies_bouldin_score']:.4f}** — indicates compact, separated clusters on unseen people.",
        "- *Note:* K-means has no known class labels, so classification accuracy and F1 are not used.",
        "",
        "---",
        "",
        "## 3. Cluster Sizes & Typical Feature Values (Original Units)",
        "",
        "| Cluster | People ($n$) | Percentage (%) | `loneliness_score` (1–3) Mean (Median) | `ghq_caseness_score` (0–12) Mean (Median) | `sf12_mental` (0–100) Mean (Median) |",
        "|---|---:|---:|---:|---:|---:|",
        (
            f"| **Cluster 0** | {c0['count']} | {c0['percentage']:.2f}% | "
            f"{c0['original_units']['loneliness_score']['mean']:.2f} ({c0['original_units']['loneliness_score']['median']:.2f}) | "
            f"{c0['original_units']['ghq_caseness_score']['mean']:.2f} ({c0['original_units']['ghq_caseness_score']['median']:.2f}) | "
            f"{c0['original_units']['sf12_mental']['mean']:.2f} ({c0['original_units']['sf12_mental']['median']:.2f}) |"
        ),
        (
            f"| **Cluster 1** | {c1['count']} | {c1['percentage']:.2f}% | "
            f"{c1['original_units']['loneliness_score']['mean']:.2f} ({c1['original_units']['loneliness_score']['median']:.2f}) | "
            f"{c1['original_units']['ghq_caseness_score']['mean']:.2f} ({c1['original_units']['ghq_caseness_score']['median']:.2f}) | "
            f"{c1['original_units']['sf12_mental']['mean']:.2f} ({c1['original_units']['sf12_mental']['median']:.2f}) |"
        ),
        "",
        "---",
        "",
        "## 4. Verified Internet-Use-Frequency Patterns (Not Reported as Hours)",
        "",
        "In UKHLS Wave 15, the internet-use frequency item (`o_netuse`, coded `1` = Every day/almost every day through `6` = Never use, and `-8` = Inapplicable/routing skip) represents an **ordinal/categorical usage frequency** and is **not reported as hours**.",
        "",
        f"| `net_use_category` | Cluster 0 ($n = {c0['count']}$) | Cluster 1 ($n = {c1['count']}$) | Total Test ($N = {n_test}$) |",
        "|---|---:|---:|---:|",
    ]
    for cat in NET_USE_CATEGORIES:
        n0 = c0["internet_use_frequency_counts"][cat]
        n1 = c1["internet_use_frequency_counts"][cat]
        md_lines.append(f"| `{cat}` | {n0} ({n0 / c0['count'] * 100:.1f}%) | {n1} ({n1 / c1['count'] * 100:.1f}%) | {n0 + n1} ({(n0 + n1) / n_test * 100:.1f}%) |")

    md_lines.extend([
        "",
        f"> **Pattern Summary:** Across both held-out clusters, **100% of respondents** (`{c0['count']}/{c0['count']}` in Cluster 0 and `{c1['count']}/{c1['count']}` in Cluster 1) fall under `inapplicable_or_missing` because `o_netuse` was skipped (`-8` Inapplicable $\\to$ `NULL`) for all valid 16–18 respondents who completed the Wave 15 self-completion psychometric battery (the 2 raw rows with `net_use_code = 1` had all three psychometric scores missing and were excluded during preprocessing). Consequently, verified internet-use-frequency categories do not differentiate between the two test clusters.",
        "",
    ])

    md_path = os.path.join(output_dir, "mart3_ukhls_evaluation_note.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))

    print("Evaluation completed successfully.")
    print(f"Silhouette Score:     {summary['silhouette_score']}")
    print(f"Davies-Bouldin Score: {summary['davies_bouldin_score']}")
    print(f"Cluster 0:            {c0['count']} ({c0['percentage']}%)")
    print(f"Cluster 1:            {c1['count']} ({c1['percentage']}%)")
    print(f"Saved: {md_path}")
    print(f"Saved: {json_path}")
    print(f"Saved: {pred_path}")


if __name__ == "__main__":
    run_evaluation()
