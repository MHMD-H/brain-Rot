import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import davies_bouldin_score, silhouette_score

BASE_DIR = Path(__file__).resolve().parent
SPLITS_DIR = BASE_DIR / "data" / "splits"
ARTIFACTS_DIR = BASE_DIR / "artifacts"
PRED_DIR = BASE_DIR / "data" / "predictions"
DOCS_DIR = BASE_DIR / "docs"

PRED_DIR.mkdir(parents=True, exist_ok=True)
DOCS_DIR.mkdir(parents=True, exist_ok=True)


def compute_test_metrics(X_test_transformed: np.ndarray, labels: np.ndarray) -> dict:
    """Compute Silhouette and Davies-Bouldin on test rows without refitting."""
    unique_clusters = np.unique(labels)
    n_nonempty = int(len(unique_clusters))
    n_samples = int(len(labels))

    if n_nonempty < 2:
        return {
            "nonempty_clusters": n_nonempty,
            "silhouette_score": None,
            "davies_bouldin_score": None,
            "metrics_applicable": False,
            "na_reason": (
                f"Not applicable: the held-out test set produced only {n_nonempty} nonempty cluster "
                f"(at least 2 nonempty clusters are required to compute Silhouette and Davies–Bouldin scores)."
            ),
        }

    if n_nonempty >= n_samples:
        return {
            "nonempty_clusters": n_nonempty,
            "silhouette_score": None,
            "davies_bouldin_score": None,
            "metrics_applicable": False,
            "na_reason": (
                "Not applicable: every test sample fell into its own cluster, so within-cluster "
                "distance cannot be evaluated."
            ),
        }

    sil = float(silhouette_score(X_test_transformed, labels))
    db = float(davies_bouldin_score(X_test_transformed, labels))
    return {
        "nonempty_clusters": n_nonempty,
        "silhouette_score": round(sil, 4),
        "davies_bouldin_score": round(db, 4),
        "metrics_applicable": True,
        "na_reason": None,
    }


def summarize_clusters(
    test_df: pd.DataFrame,
    labels: np.ndarray,
    k: int,
    profile_cols: list[str],
    descriptive_cat_col: str | None = None,
) -> list[dict]:
    """Compute counts, percentages, and typical feature values (mean & median) in original units."""
    df_eval = test_df.copy()
    df_eval["predicted_cluster"] = labels
    total_test = len(df_eval)

    profiles = []
    for cid in range(k):
        sub = df_eval[df_eval["predicted_cluster"] == cid]
        cnt = int(len(sub))
        pct = round((cnt / total_test) * 100, 1) if total_test > 0 else 0.0

        typical_values = {}
        for col in profile_cols:
            if cnt > 0 and col in sub.columns:
                typical_values[col] = {
                    "mean": round(float(sub[col].mean()), 4),
                    "median": round(float(sub[col].median()), 4),
                }
            else:
                typical_values[col] = {"mean": None, "median": None}

        entry = {
            "cluster_id": cid,
            "cluster_label": f"cluster_{cid}",
            "count": cnt,
            "percentage": pct,
            "typical_values": typical_values,
        }

        if descriptive_cat_col is not None:
            if cnt > 0:
                vc = sub[descriptive_cat_col].value_counts().sort_index()
                entry["descriptive_counts"] = {str(grp): int(v) for grp, v in vc.items()}
            else:
                entry["descriptive_counts"] = {}

        profiles.append(entry)

    return profiles


def describe_mart4_plain_language(profiles: list[dict], metrics: dict, n_test: int) -> str:
    nonempty = [p for p in profiles if p["count"] > 0]
    if not metrics["metrics_applicable"]:
        return (
            f"Only {len(nonempty)} nonempty cluster appeared among the {n_test} held-out age-18 respondents, "
            f"so cluster separation metrics are not applicable. Given the very small test sample (n={n_test}), "
            f"results should be interpreted descriptively rather than as firm behavioral groups."
        )

    parts = []
    for p in nonempty:
        tv = p["typical_values"]
        rspan_note = ""
        if "working_memory_rspan_score" in tv and tv["working_memory_rspan_score"]["median"] is not None:
            rspan_note = f", descriptive RSPAN median {tv['working_memory_rspan_score']['median']:.2f}"
        parts.append(
            f"Cluster {p['cluster_id']} (n={p['count']}, {p['percentage']}%) has typical daily social-media use "
            f"of {tv['social_media_hours']['median']:.1f} hrs (mean {tv['social_media_hours']['mean']:.1f}), "
            f"CRT reflection median {tv['cognitive_reflection_crt_score']['median']:.1f} "
            f"(mean {tv['cognitive_reflection_crt_score']['mean']:.2f}){rspan_note}"
        )

    return (
        f"On the {n_test} held-out age-18 respondents, the saved K={len(profiles)} model achieved "
        f"Silhouette = {metrics['silhouette_score']:.4f} and Davies–Bouldin = {metrics['davies_bouldin_score']:.4f}. "
        + "; ".join(parts)
        + f". Because the held-out sample is small (n={n_test}), these patterns remain exploratory and "
          f"should be paired with descriptive analysis."
    )


def describe_mart5_plain_language(profiles: list[dict], metrics: dict, n_test: int) -> str:
    nonempty = [p for p in profiles if p["count"] > 0]
    if not metrics["metrics_applicable"]:
        return (
            f"Only {len(nonempty)} nonempty cluster appeared among the {n_test} held-out participants, "
            f"so cluster separation metrics are not applicable."
        )

    parts = []
    for p in nonempty:
        tv = p["typical_values"]
        grp_str = ", ".join(f"{g}={c}" for g, c in p.get("descriptive_counts", {}).items()) or "none"
        parts.append(
            f"Cluster {p['cluster_id']} (n={p['count']} participants, {p['percentage']}%) shows typical LD change "
            f"of {tv['ld_accuracy_delta']['median']:+.3f} accuracy / {tv['ld_mean_rt_delta_seconds']['median']:+.3f}s RT "
            f"and PM change of {tv['pm_accuracy_delta']['median']:+.3f} accuracy / {tv['pm_mean_rt_delta_seconds']['median']:+.3f}s RT "
            f"(assigned interruption groups: {grp_str})"
        )

    return (
        f"On the {n_test} held-out participants (each counted once across both LD and PM tasks), the saved K={len(profiles)} "
        f"model achieved Silhouette = {metrics['silhouette_score']:.4f} and Davies–Bouldin = {metrics['davies_bouldin_score']:.4f}. "
        + "; ".join(parts)
        + ". Interruption-group labels were excluded from training and reflect experimental assignment only, not favorite platform."
    )


def evaluate_mart4(m4_meta: dict) -> dict:
    train_df = pd.read_csv(SPLITS_DIR / "mendeley_train.csv")
    test_df = pd.read_csv(SPLITS_DIR / "mendeley_test.csv")

    # Verify strict person-level separation and one row per person
    assert train_df["source_person_id"].nunique() == len(train_df)
    assert test_df["source_person_id"].nunique() == len(test_df)
    assert set(train_df["source_person_id"]).isdisjoint(set(test_df["source_person_id"]))

    pipe = joblib.load(BASE_DIR / m4_meta["pipeline_path"])
    feature_cols = m4_meta["feature_list"]
    k = int(m4_meta["selected_k"])
    preprocessing_desc = m4_meta.get(
        "preprocessing", "SimpleImputer(strategy='median') + Normalizer(norm='l2')"
    )

    # Transform and predict ONLY — NEVER refit imputer, normalizer, or K-means on test rows
    X_test = test_df[feature_cols]
    X_test_transformed = pipe[:-1].transform(X_test)
    test_labels = pipe.predict(X_test)

    # Include RSPAN in cluster profiles for descriptive transparency even if excluded from model features
    profile_cols = list(
        dict.fromkeys(
            feature_cols
            + ["social_media_hours", "working_memory_rspan_score", "cognitive_reflection_crt_score"]
        )
    )

    metrics = compute_test_metrics(X_test_transformed, test_labels)
    profiles = summarize_clusters(test_df, test_labels, k, profile_cols)
    description = describe_mart4_plain_language(profiles, metrics, len(test_df))

    # Save row-level test assignments for traceability
    pred_out = test_df.copy()
    pred_out["predicted_cluster"] = test_labels
    pred_out.to_csv(PRED_DIR / "mendeley_test_predictions.csv", index=False)

    print("=" * 78)
    print(f"PHASE 3 TEST EVALUATION — MART 4: MENDELEY AGE 18 (train={len(train_df)}, test={len(test_df)})")
    print("=" * 78)
    print(f"Preprocessing: {preprocessing_desc}")
    print(f"Features: {feature_cols} | K={k} | Small test sample warning: n_test={len(test_df)}")
    if metrics["metrics_applicable"]:
        print(f"Test Silhouette (higher better):     {metrics['silhouette_score']:.4f}")
        print(f"Test Davies-Bouldin (lower better):  {metrics['davies_bouldin_score']:.4f}")
    else:
        print(f"Test Metrics: NOT APPLICABLE — {metrics['na_reason']}")

    print("\nHeld-out Test Cluster Profiles (Original Units):")
    for p in profiles:
        print(f"  Cluster {p['cluster_id']}: n={p['count']} ({p['percentage']}%)")
        for col, stats in p["typical_values"].items():
            tag = "" if col in feature_cols else " [descriptive only]"
            if stats["mean"] is not None:
                print(f"    - {col}{tag}: mean={stats['mean']:.4f}, median={stats['median']:.4f}")
            else:
                print(f"    - {col}{tag}: empty cluster")
    print(f"\nPlain-language note: {description}")

    return {
        "model_name": "mendeley_kmeans",
        "mart": "Mart 4 — Mendeley age 18",
        "train_count": int(len(train_df)),
        "test_count": int(len(test_df)),
        "selected_k": k,
        "preprocessing": preprocessing_desc,
        "feature_list": feature_cols,
        "small_test_sample_note": f"Held-out age-18 test set is small (n={len(test_df)}); interpret cautiously.",
        "test_metrics": metrics,
        "cluster_profiles": profiles,
        "plain_language_description": description,
        "predictions_file": "data/predictions/mendeley_test_predictions.csv",
    }


def evaluate_mart5(m5_meta: dict) -> dict:
    train_df = pd.read_csv(SPLITS_DIR / "experiment_train.csv")
    test_df = pd.read_csv(SPLITS_DIR / "experiment_test.csv")

    # Verify one row per participant (never count two tasks as two people) and zero leakage
    assert train_df["source_participant_id"].nunique() == len(train_df)
    assert test_df["source_participant_id"].nunique() == len(test_df)
    assert set(train_df["source_participant_id"]).isdisjoint(set(test_df["source_participant_id"]))

    pipe = joblib.load(BASE_DIR / m5_meta["pipeline_path"])
    feature_cols = m5_meta["feature_list"]
    k = int(m5_meta["selected_k"])
    preprocessing_desc = m5_meta.get(
        "preprocessing",
        "SimpleImputer(strategy='median') + Normalizer(norm='l2') + PCA(n_components=2)",
    )

    # Transform and predict ONLY — NEVER refit imputer, normalizer, PCA, or K-means on test rows
    X_test = test_df[feature_cols]
    X_test_transformed = pipe[:-1].transform(X_test)
    test_labels = pipe.predict(X_test)

    metrics = compute_test_metrics(X_test_transformed, test_labels)
    profiles = summarize_clusters(
        test_df, test_labels, k, feature_cols, descriptive_cat_col="interrupt_group"
    )
    description = describe_mart5_plain_language(profiles, metrics, len(test_df))

    # Save row-level test assignments for traceability
    pred_out = test_df.copy()
    pred_out["predicted_cluster"] = test_labels
    pred_out.to_csv(PRED_DIR / "experiment_test_predictions.csv", index=False)

    print("\n" + "=" * 78)
    print(f"PHASE 3 TEST EVALUATION — MART 5: EXPERIMENT (train={len(train_df)}, test={len(test_df)} participants)")
    print("=" * 78)
    print(f"Preprocessing: {preprocessing_desc}")
    print(f"Features: {feature_cols} | K={k} | Unique test participants={test_df['source_participant_id'].nunique()}")
    if metrics["metrics_applicable"]:
        print(f"Test Silhouette (higher better):     {metrics['silhouette_score']:.4f}")
        print(f"Test Davies-Bouldin (lower better):  {metrics['davies_bouldin_score']:.4f}")
    else:
        print(f"Test Metrics: NOT APPLICABLE — {metrics['na_reason']}")

    print("\nHeld-out Test Cluster Profiles (Original Units + Descriptive Interruption Groups):")
    for p in profiles:
        print(f"  Cluster {p['cluster_id']}: n={p['count']} participants ({p['percentage']}%)")
        for col, stats in p["typical_values"].items():
            if stats["mean"] is not None:
                print(f"    - {col}: mean={stats['mean']:+.4f}, median={stats['median']:+.4f}")
            else:
                print(f"    - {col}: empty cluster")
        print(f"    - interrupt_group (descriptive only): {p.get('descriptive_counts', {})}")
    print(f"\nPlain-language note: {description}")

    return {
        "model_name": "experiment_kmeans",
        "mart": "Mart 5 — Interruption experiment",
        "train_count": int(len(train_df)),
        "test_count": int(len(test_df)),
        "selected_k": k,
        "preprocessing": preprocessing_desc,
        "feature_list": feature_cols,
        "participant_counting_guard": "One row per unique participant (LD and PM task deltas stored as columns; two tasks are never counted as two people).",
        "test_metrics": metrics,
        "cluster_profiles": profiles,
        "plain_language_description": description,
        "predictions_file": "data/predictions/experiment_test_predictions.csv",
    }


def write_phase3_report(m4_res: dict, m5_res: dict) -> None:
    results_json = {
        "phase": "Phase 3 — Held-Out Test Evaluation (No Refitting on Test)",
        "note": "K-means is unsupervised with no ground-truth class labels; classification accuracy and F1 are intentionally not used.",
        "models": {
            "mendeley_kmeans": m4_res,
            "experiment_kmeans": m5_res,
        },
    }
    with open(ARTIFACTS_DIR / "phase3_test_results.json", "w", encoding="utf-8") as f:
        json.dump(results_json, f, indent=2)

    def metric_str(val):
        return f"{val:.4f}" if val is not None else "Not Applicable (N/A)"

    def fmt_val(stats, signed=False, digits=2):
        if stats["mean"] is None:
            return "Empty"
        fmt = f"+.{digits}f" if signed else f".{digits}f"
        return f"med {format(stats['median'], fmt)} (mean {format(stats['mean'], fmt)})"

    rspan_col_label = (
        "Working Memory (RSPAN, 0–1)"
        if "working_memory_rspan_score" in m4_res["feature_list"]
        else "Working Memory (RSPAN, 0–1; descriptive only)"
    )

    # Build Mart 4 cluster rows
    m4_rows = []
    for p in m4_res["cluster_profiles"]:
        tv = p["typical_values"]
        m4_rows.append(
            f"| Cluster {p['cluster_id']} | {p['count']} ({p['percentage']}%) "
            f"| {fmt_val(tv['social_media_hours'], False, 2)} "
            f"| {fmt_val(tv['working_memory_rspan_score'], False, 2)} "
            f"| {fmt_val(tv['cognitive_reflection_crt_score'], False, 2)} |"
        )
    m4_cluster_table = "\n".join(m4_rows)

    # Build Mart 5 cluster rows
    m5_rows = []
    for p in m5_res["cluster_profiles"]:
        tv = p["typical_values"]
        grp_counts = ", ".join(f"{k}: {v}" for k, v in p.get("descriptive_counts", {}).items()) or "—"
        m5_rows.append(
            f"| Cluster {p['cluster_id']} | {p['count']} ({p['percentage']}%) "
            f"| {fmt_val(tv['ld_accuracy_delta'], True, 3)} "
            f"| {fmt_val(tv['ld_mean_rt_delta_seconds'], True, 3)} "
            f"| {fmt_val(tv['pm_accuracy_delta'], True, 3)} "
            f"| {fmt_val(tv['pm_mean_rt_delta_seconds'], True, 3)} "
            f"| {grp_counts} |"
        )
    m5_cluster_table = "\n".join(m5_rows)

    m4_m = m4_res["test_metrics"]
    m5_m = m5_res["test_metrics"]

    md = f"""# Phase 3 Held-Out Test Evaluation — Mart 4 & Mart 5

> **Evaluation Protocol:** Saved Phase 2 pipelines (`SimpleImputer` + `Normalizer(norm="l2")` + optional `PCA(n_components=2)` + `KMeans`) were applied to held-out people **without refitting** any component on test rows. Because K-means is unsupervised and has no ground-truth class labels, classification accuracy and F1 are **not** used.

---

## Mart 4 — Mendeley Age 18 (`mendeley_kmeans`)

### Test Results Summary
| Metric | Value |
|---|---|
| Train / Test Respondents | {m4_res['train_count']} train / **{m4_res['test_count']} test** *(small test sample)* |
| Preprocessing | `{m4_res['preprocessing']}` |
| Selected K | {m4_res['selected_k']} |
| Test Silhouette Score *(higher is better)* | {metric_str(m4_m['silhouette_score'])} |
| Test Davies–Bouldin Score *(lower is better)* | {metric_str(m4_m['davies_bouldin_score'])} |
| Features Used | `{', '.join(m4_res['feature_list'])}` |

{f"> **Metric Note:** {m4_m['na_reason']}" if not m4_m['metrics_applicable'] else ""}

### Held-Out Cluster Sizes & Typical Feature Values (Original Units)
| Cluster | Test Respondents (%) | Social Media Hours/Day | {rspan_col_label} | Cognitive Reflection (CRT, 0–3) |
|---|---:|---|---|---|
{m4_cluster_table}

**Plain-Language Description:** {m4_res['plain_language_description']}

---

## Mart 5 — Interruption Experiment (`experiment_kmeans`)

### Test Results Summary
| Metric | Value |
|---|---|
| Train / Test Participants | {m5_res['train_count']} train / **{m5_res['test_count']} test** *(unique participants; never counting 2 tasks as 2 people)* |
| Preprocessing | `{m5_res['preprocessing']}` |
| Selected K | {m5_res['selected_k']} |
| Test Silhouette Score *(higher is better)* | {metric_str(m5_m['silhouette_score'])} |
| Test Davies–Bouldin Score *(lower is better)* | {metric_str(m5_m['davies_bouldin_score'])} |
| Features Used | `{', '.join(m5_res['feature_list'])}` |

{f"> **Metric Note:** {m5_m['na_reason']}" if not m5_m['metrics_applicable'] else ""}

### Held-Out Cluster Sizes, Typical Task Changes (Original Units) & Interruption Groups
| Cluster | Test Participants (%) | LD Accuracy Delta | LD Mean RT Delta (s) | PM Accuracy Delta | PM Mean RT Delta (s) | Interruption Group Counts *(descriptive only)* |
|---|---:|---|---|---|---|---|
{m5_cluster_table}

**Plain-Language Description:** {m5_res['plain_language_description']}
"""
    (DOCS_DIR / "phase3_test_evaluation.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    with open(ARTIFACTS_DIR / "phase2_training_metadata.json", "r", encoding="utf-8") as f:
        p2_meta = json.load(f)

    m4_results = evaluate_mart4(p2_meta["models"]["mendeley_kmeans"])
    m5_results = evaluate_mart5(p2_meta["models"]["experiment_kmeans"])
    write_phase3_report(m4_results, m5_results)

    print("\nPhase 3 Completed! Saved:")
    print("  1) data/predictions/mendeley_test_predictions.csv")
    print("  2) data/predictions/experiment_test_predictions.csv")
    print("  3) artifacts/phase3_test_results.json")
    print("  4) docs/phase3_test_evaluation.md")