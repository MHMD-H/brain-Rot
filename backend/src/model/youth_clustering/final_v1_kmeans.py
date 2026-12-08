"""Three descriptive K-Means experiments on the validated 55-column V1 mart."""

import argparse
import hashlib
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
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

MODEL_ROOT = Path(__file__).resolve().parents[1] / "final_mart_prediction"
sys.path.insert(0, str(MODEL_ROOT))
from config import KEY, TARGET, FLAGS  # noqa: E402
from preprocessing.final_mart_v1 import DEFAULT_INPUT, load_final_mart  # noqa: E402
from preprocessing.feature_contract import BASELINE  # noqa: E402

OUTPUT = Path(__file__).with_name("output") / "final_v1"
SEED = 42
CHOSEN_ELEVEN = (
    "youth_social_media_hours", "parent_avg_total_screen_hours",
    "parent_avg_perceived_impact_ordinal", "ukhls_avg_loneliness_score",
    "ukhls_avg_ghq_caseness_score", "mendeley_avg_crt_score",
    "mendeley_avg_rspan_score", "interruption_avg_post_rt_seconds",
    "interruption_avg_accuracy_delta", "country", "gender_group",
)


def experiment(frame, name, features, categorical, output, k_values):
    numeric = [column for column in features if column not in categorical]
    text_columns = [column for column in categorical if column in ("country", "gender_group")]
    answer_columns = [column for column in categorical if column not in text_columns]
    transforms = [
        ("numeric", Pipeline([("impute", SimpleImputer(strategy="median", keep_empty_features=True)),
                              ("scale", StandardScaler())]), numeric),
        ("categorical", Pipeline([("impute", SimpleImputer(strategy="constant", fill_value="Unknown")),
                                  ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), text_columns),
    ]
    if answer_columns:
        transforms.append(("answers", Pipeline([("impute", SimpleImputer(strategy="constant", fill_value=-1)),
                                                  ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), answer_columns))
    preprocessor = ColumnTransformer(transforms, sparse_threshold=0)
    x = preprocessor.fit_transform(frame[list(features)])
    grid = []
    models = {}
    for k in k_values:
        model = KMeans(n_clusters=k, init="k-means++", n_init=10, random_state=SEED)
        predicted = model.fit_predict(x)
        sizes = np.bincount(predicted, minlength=k)
        if sizes.min() < 2:
            continue
        grid.append({"k": k, "silhouette": float(silhouette_score(x, predicted, sample_size=min(1000, len(x)), random_state=SEED)),
                     "davies_bouldin": float(davies_bouldin_score(x, predicted)),
                     "smallest_cluster": int(sizes.min()), "inertia": float(model.inertia_)})
        models[k] = model
    if not grid:
        raise ValueError(f"No valid clusters for {name}")
    winner = max(grid, key=lambda row: (row["silhouette"], -row["davies_bouldin"]))
    kmeans = models[winner["k"]]
    labels = kmeans.predict(x)
    assigned = frame.assign(_cluster=labels)
    clusters = []
    for cluster, rows in assigned.groupby("_cluster", sort=True):
        unique = rows.drop_duplicates(KEY)
        q7 = unique[TARGET].value_counts(dropna=False)
        clusters.append({"id": int(cluster), "rows": len(rows), "distinct_youth": int(unique[KEY].nunique()),
                         "linked_row_pct": round(float(rows[list(FLAGS)].eq(1).all(axis=1).mean() * 100), 2),
                         "mean_youth_hours": float(rows["youth_social_media_hours"].mean()),
                         "q7_unique_youth_counts": {"missing" if pd.isna(code) else str(int(code)): int(count)
                                                    for code, count in q7.items()}})
    output.mkdir(parents=True, exist_ok=True)
    joblib.dump(Pipeline([("preprocess", preprocessor), ("kmeans", kmeans)]), output / f"{name}.joblib")
    return {"name": name, "rows": len(frame), "distinct_youth": int(frame[KEY].nunique()),
            "features": list(features), "selected_k": winner["k"], "grid": grid, "clusters": clusters,
            "interpretation": "Cluster numbers are arbitrary; linked status and Q7 are descriptive only unless listed as features."}


def run(path=DEFAULT_INPUT, output=OUTPUT):
    loader, source, audit = load_final_mart(path)
    matched, _ = loader.select_cohort(source)
    output = Path(output)
    scenarios = {
        "all_rows_baseline": (source, BASELINE, ("country", "gender_group"), range(2, 6)),
        "linked_vs_unlinked_k2": (source, (*BASELINE, *FLAGS), ("country", "gender_group"), (2,)),
        "priority2_integrated": (matched, CHOSEN_ELEVEN,
                                 ("country", "gender_group"), range(2, 6)),
    }
    result = {"source_file": str(path), "source_sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
              "source_rows": len(source), "source_distinct_youth": int(source[KEY].nunique()),
              "matched_rows": len(matched), "matched_distinct_youth": int(matched[KEY].nunique()),
              "experiments": {}}
    for name, (frame, features, categorical, k_values) in scenarios.items():
        result["experiments"][name] = experiment(frame, name, features, categorical, output, k_values)
        (output / "report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    print(json.dumps({name: value["selected_k"] for name, value in run(args.input, args.output)["experiments"].items()}))
