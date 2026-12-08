"""Reproduce the original all-column K-Means baseline on the full final mart."""

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.model_selection import ParameterGrid, train_test_split
from sklearn.pipeline import Pipeline

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_matched import SEED, q7_code, score, source_rows
from final_mart_preprocessor import COLUMNS, DEFAULT_CSV, KEY, OUTCOME, make_pipeline


OUTPUT = Path(__file__).resolve().parents[1] / "output" / "all_column_baseline"
EXCLUDED = {"final_mart_id", KEY, "fl579_youth_respondent_id", OUTCOME}
CATEGORICAL = ["country", "gender_group", "crt_performance_group", "interruption_task_code"]
NUMERIC = [column for column in COLUMNS if column not in EXCLUDED | set(CATEGORICAL)]
FEATURES = [column for column in COLUMNS if column not in EXCLUDED]


def run(path=DEFAULT_CSV, output=OUTPUT, k_values=range(2, 11)):
    path, output = Path(path), Path(output)
    rows = source_rows(path)
    for column in NUMERIC:
        rows[column] = pd.to_numeric(rows[column], errors="raise")
    people = rows.drop_duplicates(KEY)
    train_ids, test_ids = train_test_split(
        people[KEY], test_size=.2, random_state=SEED, stratify=people["age_years"]
    )
    train = rows.loc[rows[KEY].isin(train_ids)].copy()
    test = rows.loc[rows[KEY].isin(test_ids)].copy()
    if set(train[KEY]) & set(test[KEY]):
        raise AssertionError("A respondent appears in both splits")
    weights = 1 / train.groupby(KEY)[KEY].transform("size")
    grid, models = [], {}
    for params in ParameterGrid({"n_clusters": list(k_values)}):
        k = params["n_clusters"]
        model = Pipeline([
            ("preprocess", make_pipeline(NUMERIC, CATEGORICAL, add_missing_indicators=True)),
            ("kmeans", KMeans(n_clusters=k, init="k-means++", n_init=20, random_state=SEED)),
        ])
        model.fit(train[FEATURES], kmeans__sample_weight=weights)
        labels = model.predict(train[FEATURES])
        metrics = score(model.named_steps["preprocess"].transform(train[FEATURES]), labels, 2000)
        sizes = np.bincount(labels, minlength=k)
        youth_counts = train.assign(cluster=labels).groupby("cluster")[KEY].nunique().reindex(range(k), fill_value=0)
        grid.append({"k": k, **metrics, "cluster_sizes": sizes.tolist(),
                     "smallest_distinct_youth": int(youth_counts.min())})
        models[k] = model
    eligible = [row for row in grid
                if row["smallest_distinct_youth"] >= max(20, len(train_ids) * .01)]
    if not eligible:
        raise ValueError("No K has enough distinct youths in every cluster")
    best = max(eligible, key=lambda item: (item["silhouette"], -item["davies_bouldin"], -item["k"]))
    model = models[best["k"]]
    test_labels = model.predict(test[FEATURES])
    test_score = score(model.named_steps["preprocess"].transform(test[FEATURES]), test_labels, 2000)
    all_labels = model.predict(rows[FEATURES])
    assigned = rows.assign(cluster=all_labels)
    clusters = []
    for cluster_id, group in assigned.groupby("cluster", sort=True):
        youth = group.drop_duplicates(KEY).copy()
        q7 = youth[OUTCOME].map(q7_code)
        matched = group["mendeley_matched"].mean() >= .5
        clusters.append({
            "id": int(cluster_id),
            "title": ("Rows with Mendeley and interruption matches" if matched else
                      "Rows without Mendeley or interruption matches"),
            "size": int(len(group)),
            "distinct_youth": int(youth[KEY].nunique()),
            "share_percent": round(100 * len(group) / len(rows), 2),
            "mean_age": round(float(youth["age_years"].mean()), 2),
            "mean_hours": round(float(youth["youth_social_media_hours"].mean()), 2),
            "q7_counts": {str(code): int(count) for code, count in q7.value_counts().items()},
            "matched_rows": int(group["mendeley_matched"].sum()),
        })
    report = {
        "run_type": "all_column_baseline",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "source_file": path.name, "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "source_rows": len(rows), "distinct_youth": int(rows[KEY].nunique()),
        "train_rows": len(train), "test_rows": len(test),
        "train_respondents": len(train_ids), "test_respondents": len(test_ids),
        "feature_columns": FEATURES, "excluded_columns": sorted(EXCLUDED),
        "grid": grid, "selected_k": best["k"], "train_metrics": best,
        "test_metrics": test_score, "clusters": clusters,
        "interpretation": "Baseline separation is driven mainly by the presence or absence of cognitive-source matches.",
    }
    output.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, output / "baseline_kmeans_pipeline.joblib")
    (output / "baseline_summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    report = run(args.path, args.output)
    print(json.dumps({
        "rows": report["source_rows"], "youth": report["distinct_youth"],
        "selected_k": report["selected_k"],
        "train_silhouette": report["train_metrics"]["silhouette"],
        "test_silhouette": report["test_metrics"]["silhouette"],
    }, indent=2))


if __name__ == "__main__":
    main()
