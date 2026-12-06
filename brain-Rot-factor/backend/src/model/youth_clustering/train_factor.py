"""Train and evaluate leakage-safe multi-feature youth clusters in youth_clustering."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import calinski_harabasz_score, davies_bouldin_score, silhouette_score
from sklearn.model_selection import ParameterGrid, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder

if __package__:
    from .factor_preprocessing import (
        CONTEXT_NUMERIC, DEFAULT_CSV, FEATURE_MODES, KEY, OUTCOME,
        build_feature_pipeline, load_deduplicated_youth,
    )
else:
    from factor_preprocessing import (
        CONTEXT_NUMERIC, DEFAULT_CSV, FEATURE_MODES, KEY, OUTCOME,
        build_feature_pipeline, load_deduplicated_youth,
    )


OUTPUT = Path(__file__).with_name("output") / "factor_multifeature"
SEED = 42
Q7 = {
    "1": "Very positive",
    "2": "Rather positive",
    "3": "Neither positive nor negative",
    "4": "Rather negative",
    "5": "Very negative",
    "6": "Don't know",
    "missing": "Missing",
    "other": "Other or inapplicable",
}
BANDS = [0, 1, 2, 4, 6, 8, 24.000001]
BAND_LABELS = ["0–<1", "1–<2", "2–<4", "4–<6", "6–<8", "8–24"]


def score_clustering(X: np.ndarray, labels: np.ndarray, sample_size: int | None = None) -> dict[str, float]:
    if len(np.unique(labels)) < 2:
        raise ValueError("K-Means produced fewer than two clusters")
    n_sample = min(sample_size or len(X), len(X))
    return {
        "silhouette": float(silhouette_score(X, labels, sample_size=n_sample, random_state=SEED)),
        "davies_bouldin": float(davies_bouldin_score(X, labels)),
        "calinski_harabasz": float(calinski_harabasz_score(X, labels)),
    }


def q7_code(value) -> str:
    if pd.isna(value):
        return "missing"
    try:
        code = str(int(value))
    except (TypeError, ValueError):
        return "other"
    return code if code in Q7 else "other"


def _usage_tier(median_hours: float, q33: float, q67: float) -> str:
    if median_hours < 0.75:
        return "Minimal usage"
    if median_hours < q33:
        return "Light usage"
    if median_hours <= q67:
        return "Moderate usage"
    if median_hours < 5.0:
        return "High usage"
    return "Very heavy usage"


def build_profiles(youth: pd.DataFrame, labels: np.ndarray) -> list[dict]:
    people = youth.copy()
    people["cluster"] = labels
    people["q7_code"] = people[OUTCOME].map(q7_code)
    people["hours_band"] = pd.cut(
        people["youth_social_media_hours"],
        bins=BANDS,
        labels=BAND_LABELS,
        right=False,
        include_lowest=True,
    )
    q33, q67 = people["youth_social_media_hours"].quantile([1 / 3, 2 / 3])
    result = []

    for cluster_id, group in people.groupby("cluster", sort=True):
        age_counts = {str(age): int((group["age_years"] == age).sum()) for age in (16, 17, 18)}
        mean_age = float(group["age_years"].mean())
        mean_hours = float(group["youth_social_media_hours"].mean())
        median_hours = float(group["youth_social_media_hours"].median())
        p25_hours = float(group["youth_social_media_hours"].quantile(0.25))
        p75_hours = float(group["youth_social_media_hours"].quantile(0.75))

        major_age = max(age_counts, key=age_counts.get)
        age_share = age_counts[major_age] / len(group)
        age_phrase = f"age {major_age}" if age_share >= 0.85 else f"mean age {mean_age:.1f}"

        genders = group["gender_group"].fillna("Unknown").value_counts()
        gender_phrase = (
            str(genders.index[0]).replace("_", " ")
            if genders.iloc[0] / len(group) >= 0.85
            else "mixed genders"
        )
        tier = _usage_tier(median_hours, float(q33), float(q67))
        countries = group["country"].fillna("Unknown").value_counts().head(5)
        top_countries = {str(k): int(v) for k, v in countries.items()}

        result.append({
            "id": int(cluster_id),
            "title": f"{tier} · {age_phrase}, {gender_phrase} · {median_hours:.2f} median h",
            "description": (
                f"{tier} profile ({age_phrase}, {gender_phrase}). "
                f"Median school-day social-media duration is {median_hours:.2f} hours "
                f"(IQR {p25_hours:.2f}–{p75_hours:.2f}h; mean {mean_hours:.2f}h). "
                "This is an unweighted descriptive profile, not a clinical diagnosis."
            ),
            "size": int(len(group)),
            "share_percent": round(100 * len(group) / len(people), 2),
            "mean_age": round(mean_age, 2),
            "mean_hours": round(mean_hours, 2),
            "median_hours": round(median_hours, 2),
            "p25_hours": round(p25_hours, 2),
            "p75_hours": round(p75_hours, 2),
            "age_counts": age_counts,
            "gender_counts": {str(k): int(v) for k, v in group["gender_group"].fillna("Unknown").value_counts().items()},
            "top_countries": top_countries,
            "hours_band_counts": {band: int((group["hours_band"] == band).sum()) for band in BAND_LABELS},
            "q7_counts": {code: int((group["q7_code"] == code).sum()) for code in Q7},
        })
    return result


def _naive_multifeature_baseline(train: pd.DataFrame, test: pd.DataFrame, k: int) -> dict[str, float] | None:
    naive_num = ["age_years", "youth_social_media_hours", *[c for c in CONTEXT_NUMERIC if train[c].notna().any()]]
    naive_cat = ["gender_group", "country"]
    prep = ColumnTransformer([
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", MinMaxScaler())]), naive_num),
        ("cat", Pipeline([
            ("imp", SimpleImputer(strategy="constant", fill_value="Unknown")),
            ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]), naive_cat),
    ])
    X_tr = prep.fit_transform(train[naive_num + naive_cat])
    X_te = prep.transform(test[naive_num + naive_cat])
    km = KMeans(n_clusters=k, init="k-means++", n_init=10, random_state=SEED).fit(X_tr)
    te_labels = km.predict(X_te)
    if len(np.unique(km.labels_)) < 2 or len(np.unique(te_labels)) < 2:
        return None
    tr_scores = score_clustering(X_tr, km.labels_, sample_size=2000)
    te_scores = score_clustering(X_te, te_labels, sample_size=2000)
    return {
        "k": int(k),
        "raw_feature_dims": int(X_tr.shape[1]),
        "train_silhouette": round(tr_scores["silhouette"], 4),
        "test_silhouette": round(te_scores["silhouette"], 4),
        "smallest_train_cluster": int(np.bincount(km.labels_, minlength=k).min()),
    }


def run(
    path: str | Path = DEFAULT_CSV,
    output: str | Path = OUTPUT,
    mode: str = "pca_multifeature",
    k_values: range | list[int] = range(3, 10),
    test_size: float = 0.2,
    min_cluster_pct: float = 0.03,
    include_baseline: bool = True,
) -> dict:
    csv_path, output_dir = Path(path), Path(output)
    if mode not in FEATURE_MODES:
        raise ValueError(f"mode must be one of {FEATURE_MODES}; got {mode!r}")
    if not 0 < test_size < 1:
        raise ValueError("test_size must be between 0 and 1")

    source, youth = load_deduplicated_youth(csv_path)
    available_ctx = [col for col in CONTEXT_NUMERIC if col in youth.columns and youth[col].notna().any()]

    stratify = youth["age_years"] if (youth["age_years"].notna().all() and youth["age_years"].value_counts().min() >= 2) else None
    train_idx, test_idx = train_test_split(
        np.arange(len(youth)),
        test_size=test_size,
        random_state=SEED,
        stratify=stratify,
    )
    train = youth.iloc[train_idx].reset_index(drop=True)
    test = youth.iloc[test_idx].reset_index(drop=True)
    if set(train[KEY]) & set(test[KEY]):
        raise AssertionError("Respondent leaked across the train/test split")

    k_list = sorted({int(k) for k in k_values})
    if not k_list or k_list[0] < 2 or k_list[-1] >= len(train):
        raise ValueError("k_values must be between 2 and the training row count")

    _, input_cols = build_feature_pipeline(mode=mode, available_context=available_ctx, seed=SEED)

    grid = []
    models = {}
    for params in ParameterGrid({"n_clusters": k_list}):
        k = params["n_clusters"]
        prep, _ = build_feature_pipeline(mode=mode, available_context=available_ctx, seed=SEED)
        model = Pipeline([
            ("preprocess", prep),
            ("kmeans", KMeans(n_clusters=k, init="k-means++", n_init=20, random_state=SEED)),
        ])
        labels = model.fit_predict(train[input_cols])
        transformed = model.named_steps["preprocess"].transform(train[input_cols])
        metrics = score_clustering(transformed, labels, sample_size=2000)
        sizes = np.bincount(labels, minlength=k).tolist()
        grid.append({
            "k": k,
            **metrics,
            "inertia": float(model.named_steps["kmeans"].inertia_),
            "cluster_sizes": sizes,
            "smallest_cluster": int(min(sizes)),
            "latent_dims": int(transformed.shape[1]),
        })
        models[k] = model

    min_size = max(15, int(len(train) * min_cluster_pct))
    eligible = [row for row in grid if row["smallest_cluster"] >= min_size]
    if not eligible:
        min_size_fallback = max(10, int(len(train) * 0.01))
        eligible = [row for row in grid if row["smallest_cluster"] >= min_size_fallback]
    if not eligible:
        eligible = grid

    best = max(eligible, key=lambda row: (round(row["silhouette"], 6), -row["davies_bouldin"], -row["k"]))
    model = models[best["k"]]

    test_transformed = model.named_steps["preprocess"].transform(test[input_cols])
    test_labels = model.named_steps["kmeans"].predict(test_transformed)
    test_metrics = score_clustering(test_transformed, test_labels, sample_size=2000)
    test_metrics["cluster_sizes"] = np.bincount(test_labels, minlength=best["k"]).tolist()

    all_labels = model.predict(youth[input_cols])
    digest = hashlib.sha256(csv_path.read_bytes()).hexdigest()

    pca_variance = None
    if "pca" in model.named_steps["preprocess"].named_steps:
        pca_step = model.named_steps["preprocess"].named_steps["pca"]
        pca_variance = [round(float(v), 4) for v in pca_step.explained_variance_ratio_]

    baseline = _naive_multifeature_baseline(train, test, best["k"]) if include_baseline else None

    report = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "source_file": csv_path.name,
        "source_sha256": digest,
        "source_gold_view": "main-db.gold.v_five_source_final_mart",
        "source_rows": len(source),
        "distinct_youth": len(youth),
        "train_rows": len(train),
        "test_rows": len(test),
        "feature_mode": mode,
        "feature_columns": input_cols,
        "excluded_age18_only_columns": "mendeley_* and interruption_* (NULL for ages 16-17)",
        "descriptive_only_columns": [OUTCOME, KEY],
        "missing_before": youth[input_cols].isna().sum().astype(int).to_dict(),
        "pca_explained_variance_ratio": pca_variance,
        "latent_dimensions": best["latent_dims"],
        "method": {
            "algorithm": "KMeans",
            "init": "k-means++",
            "n_init": 20,
            "random_state": SEED,
            "k_values": k_list,
            "test_fraction": test_size,
            "min_cluster_pct": min_cluster_pct,
            "selection": (
                "Highest training Silhouette among K with every cluster >= 3% of training "
                "(fallback 1%); Davies-Bouldin breaks ties."
            ),
            "train_silhouette_sample": min(2000, len(train)),
            "test_silhouette_sample": min(2000, len(test)),
        },
        "grid": grid,
        "selected_k": best["k"],
        "train_metrics": best,
        "test_metrics": test_metrics,
        "naive_multifeature_baseline": baseline,
        "clusters": build_profiles(youth, all_labels),
        "q7_categories": Q7,
        "versions": {
            "python": sys.version.split()[0],
            "pandas": pd.__version__,
            "scikit_learn": sklearn.__version__,
        },
        "limitations": [
            "Profiles describe self-reported school-day use and group context, not clinical diagnoses or causation.",
            "Q7 is displayed strictly as external context and was never used during preprocessing or clustering.",
            "Mendeley and Interruption columns exist only at age 18 and are excluded so ages 16-17 are never dropped or distorted.",
            "Country is encoded via training-only smoothed usage statistics rather than 27 sparse one-hot columns.",
            "Reported hours are log1p-transformed after 98th-percentile winsorization on training data so extreme 13-24h outliers do not collapse normal users.",
        ],
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, output_dir / "youth_kmeans_pipeline.joblib")
    (output_dir / "cluster_summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return report


def resolve_csv_path(explicit_path: Path | None) -> Path:
    if explicit_path is not None:
        if explicit_path.is_file():
            return explicit_path
        raise FileNotFoundError(f"final-mart.csv not found at {explicit_path}")

    candidates = [
        Path.cwd() / "final-mart.csv",
        DEFAULT_CSV,
        Path.home() / "Downloads" / "final-mart.csv",
        Path.home() / "Downloads" / "factor" / "final-mart.csv",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("Could not locate final-mart.csv; pass --path explicitly.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", type=Path, default=None, help="Path to final-mart.csv")
    parser.add_argument("--output", type=Path, default=OUTPUT, help="Output directory for model and summary")
    parser.add_argument("--mode", choices=FEATURE_MODES, default="pca_multifeature")
    parser.add_argument("--k-min", type=int, default=3)
    parser.add_argument("--k-max", type=int, default=9)
    parser.add_argument("--min-cluster-pct", type=float, default=0.03)
    parser.add_argument("--no-baseline", action="store_true", help="Skip naive baseline comparison")
    args = parser.parse_args()

    csv_path = resolve_csv_path(args.path)
    result = run(
        path=csv_path,
        output=args.output,
        mode=args.mode,
        k_values=range(args.k_min, args.k_max + 1),
        min_cluster_pct=args.min_cluster_pct,
        include_baseline=not args.no_baseline,
    )
    summary = {
        "feature_mode": result["feature_mode"],
        "source_rows": result["source_rows"],
        "distinct_youth": result["distinct_youth"],
        "train_rows": result["train_rows"],
        "test_rows": result["test_rows"],
        "selected_k": result["selected_k"],
        "train_silhouette": round(result["train_metrics"]["silhouette"], 4),
        "test_silhouette": round(result["test_metrics"]["silhouette"], 4),
        "train_davies_bouldin": round(result["train_metrics"]["davies_bouldin"], 4),
        "test_davies_bouldin": round(result["test_metrics"]["davies_bouldin"], 4),
        "naive_baseline": result["naive_multifeature_baseline"],
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
