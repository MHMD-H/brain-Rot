"""A small, one-row-per-youth clustering pipeline for the full final mart."""

import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import davies_bouldin_score, silhouette_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "preprocessing"))
from final_mart_preprocessor import DEFAULT_CSV, FinalMartPreprocessor, KEY, OUTCOME


OUTPUT = Path(__file__).with_name("output") / "simple_all_youth"
NUMERIC = [
    "youth_social_media_hours", "parent_avg_perceived_impact_ordinal",
    "ukhls_avg_loneliness_score", "mendeley_avg_crt_score",
    "mendeley_avg_rspan_score",
]
CATEGORICAL = ["country", "gender_group"]
FEATURES = NUMERIC + CATEGORICAL
CHANGING = ["mendeley_avg_crt_score", "mendeley_avg_rspan_score"]


def q7_code(value):
    if pd.isna(value):
        return "missing"
    code = str(int(value))
    return code if code in {"1", "2", "3", "4", "5", "6"} else "other"


def one_row_per_youth(raw):
    """Keep stable values once and average only the two varying selected measures."""
    raw = raw.copy()
    raw["linked"] = ((raw["mendeley_matched"] == 1) &
                     (raw["interruption_matched"] == 1)).astype(int)
    stable = [column for column in FEATURES + [OUTCOME, "age_years", "linked"]
              if column not in CHANGING]
    if raw.groupby(KEY)[stable].nunique(dropna=False).gt(1).any().any():
        raise ValueError("A youth has conflicting stable values across mart rows")
    youth = raw.groupby(KEY, sort=False).first().reset_index()
    means = raw.groupby(KEY)[CHANGING].mean()
    for column in CHANGING:
        youth[column] = youth[KEY].map(means[column])
    return youth


def run(path=DEFAULT_CSV, output=OUTPUT, k_values=range(2, 11)):
    raw = FinalMartPreprocessor(path).load()
    if raw[KEY].isna().any() or raw["final_mart_id"].duplicated().any():
        raise ValueError("Youth IDs must be present and mart row IDs unique")
    for column in NUMERIC + ["age_years"]:
        raw[column] = pd.to_numeric(raw[column], errors="raise")
    if (raw["age_years"].notna() & ~raw["age_years"].between(16, 18)).any():
        raise ValueError("Youth age must be 16–18")
    if (raw["youth_social_media_hours"].notna() &
            ~raw["youth_social_media_hours"].between(0, 24)).any():
        raise ValueError("Youth social-media hours must be 0–24")
    youth = one_row_per_youth(raw)
    if youth[KEY].duplicated().any():
        raise AssertionError("More than one row remains for a youth")
    k_values = sorted(set(k_values))
    if not k_values or min(k_values) < 2:
        raise ValueError("K must start at 2 or more")

    train, test = train_test_split(
        youth, test_size=.2, random_state=42, stratify=youth["linked"]
    )
    grid = []
    models = {}
    for k in k_values:
        preprocess = ColumnTransformer([
            ("number", Pipeline([
                ("fill", SimpleImputer(strategy="median", keep_empty_features=True)),
                ("scale", StandardScaler()),
            ]), NUMERIC),
            ("category", Pipeline([
                ("fill", SimpleImputer(strategy="constant", fill_value="Unknown")),
                ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
            ]), CATEGORICAL),
        ], transformer_weights={"category": .5})
        model = Pipeline([
            ("preprocess", preprocess),
            ("kmeans", KMeans(n_clusters=k, init="k-means++", n_init=20, random_state=42)),
        ])
        model.fit(train[FEATURES])
        labels = model.predict(train[FEATURES])
        values = model.named_steps["preprocess"].transform(train[FEATURES])
        sizes = np.bincount(labels, minlength=k)
        grid.append({
            "k": k,
            "train_silhouette": float(silhouette_score(
                values, labels, sample_size=min(2000, len(train)), random_state=42)),
            "train_davies_bouldin": float(davies_bouldin_score(values, labels)),
            "inertia": float(model.named_steps["kmeans"].inertia_),
            "smallest_cluster": int(sizes.min()),
        })
        models[k] = model

    eligible = [item for item in grid
                if item["smallest_cluster"] >= max(20, int(len(train) * .01))]
    if not eligible:
        raise ValueError("No tested K has sufficiently sized clusters")
    best = max(eligible, key=lambda item: (
        item["train_silhouette"], -item["train_davies_bouldin"], -item["k"]))
    model = models[best["k"]]
    test_labels = model.predict(test[FEATURES])
    test_values = model.named_steps["preprocess"].transform(test[FEATURES])
    youth["cluster"] = model.predict(youth[FEATURES])

    clusters = []
    for number, group in youth.groupby("cluster"):
        q7 = group[OUTCOME].map(q7_code).value_counts()
        clusters.append({
            "id": int(number), "youths": len(group),
            "linked": int(group["linked"].sum()),
            "unlinked": int((group["linked"] == 0).sum()),
            "mean_hours": float(group["youth_social_media_hours"].mean()),
            "mean_age": float(group["age_years"].mean()),
            "top_country": str(group["country"].mode().iloc[0]),
            "top_gender": str(group["gender_group"].mode().iloc[0]),
            "q7_counts": {str(value): int(count) for value, count in q7.items()},
        })
    report = {
        "source_rows": len(raw), "distinct_youth": len(youth),
        "linked_youth": int(youth["linked"].sum()),
        "unlinked_youth": int((youth["linked"] == 0).sum()),
        "train_youth": len(train), "test_youth": len(test),
        "features": FEATURES,
        "missing_before": youth[FEATURES].isna().sum().astype(int).to_dict(),
        "k_grid": grid, "selected_k": best["k"],
        "train_silhouette": best["train_silhouette"],
        "test_silhouette": float(silhouette_score(
            test_values, test_labels, sample_size=min(2000, len(test)), random_state=42)),
        "test_davies_bouldin": float(davies_bouldin_score(test_values, test_labels)),
        "clusters": clusters,
        "note": "Linked is shown after clustering, not used as a feature. Missing Mendeley scores for unlinked youths are filled with training medians; source-group averages are not individual scores.",
    }
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, output / "pipeline.joblib")
    (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    result = run(args.path, args.output)
    print(json.dumps({key: result[key] for key in (
        "distinct_youth", "linked_youth", "unlinked_youth", "selected_k",
        "train_silhouette", "test_silhouette")}, indent=2))
