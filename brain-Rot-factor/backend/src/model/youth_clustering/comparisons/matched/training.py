"""Split respondents, select K on training data, and save the fitted model."""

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
from sklearn.model_selection import ParameterGrid, train_test_split
from sklearn.pipeline import Pipeline

from .config import (
    CATEGORICAL, DEFAULT_CSV, DISPLAY_CATEGORICAL, EXCLUDED, KEY,
    OUTPUT, PROFILE_COLUMNS, Q7, SEED, UNIQUE_BLOCKS, VARIANT_BLOCKS,
)
from .data import one_row_per_youth, source_rows
from .preprocessing import make_balanced_pipeline
from .reporting import profiles, score


def run(path=DEFAULT_CSV, output=None, k_values=range(2, 11), test_size=.2,
        unique_youth=False):
    path = Path(path)
    output = Path(output) if output is not None else OUTPUT / "unique_youth" if unique_youth else OUTPUT
    source = source_rows(path)
    matched = source.loc[(source["mendeley_matched"] == 1) &
                         (source["interruption_matched"] == 1)].copy()
    rows = one_row_per_youth(matched) if unique_youth else matched
    if rows.empty:
        raise ValueError("No rows have both Mendeley and interruption group matches")
    if not 0 < test_size < 1:
        raise ValueError("test_size must be between zero and one")
    respondents = rows.drop_duplicates(KEY)
    train_ids, test_ids = train_test_split(
        respondents[KEY], test_size=test_size, random_state=SEED,
        stratify=respondents["age_years"] if respondents["age_years"].notna().all() else None,
    )
    train = rows.loc[rows[KEY].isin(train_ids)].copy()
    test = rows.loc[rows[KEY].isin(test_ids)].copy()
    if set(train[KEY]) & set(test[KEY]):
        raise AssertionError("Respondent leaked across the train/test split")
    k_values = sorted({int(k) for k in k_values})
    if not k_values or k_values[0] < 2 or k_values[-1] >= len(train):
        raise ValueError("K values must be between 2 and the training row count")

    # Every final-mart match row stays, while each respondent has total fit weight 1.
    # Keep all of one respondent's rows together in the same split.
    weights = 1 / train.groupby(KEY)[KEY].transform("size")
    grid = []
    models = {}
    variants = {"chosen_eleven": UNIQUE_BLOCKS} if unique_youth else VARIANT_BLOCKS
    for variant, blocks in variants.items():
        columns = [column for part in blocks.values() for column in part] + CATEGORICAL
        for params in ParameterGrid({"n_clusters": k_values}):
            k = params["n_clusters"]
            model = Pipeline([
                ("preprocess", make_balanced_pipeline(blocks)),
                ("kmeans", KMeans(n_clusters=k, init="k-means++", n_init=20, random_state=SEED)),
            ])
            model.fit(train[columns], kmeans__sample_weight=weights)
            labels = model.predict(train[columns])
            transformed = model.named_steps["preprocess"].transform(train[columns])
            metrics = score(transformed, labels, sample_size=2000)
            sizes = np.bincount(labels, minlength=k).tolist()
            cluster_youth_counts = train.assign(cluster=labels).groupby("cluster")[KEY].nunique().reindex(range(k), fill_value=0)
            grid.append({"variant": variant, "k": k, **metrics,
                         "inertia": float(model.named_steps["kmeans"].inertia_),
                         "cluster_sizes": sizes, "smallest_cluster": min(sizes),
                         "smallest_distinct_youth": int(cluster_youth_counts.min())})
            models[(variant, k)] = model
    eligible = [row for row in grid
                if row["smallest_distinct_youth"] >= max(20, len(train_ids) * .01)]
    if not eligible:
        raise ValueError("All candidate K values created clusters with fewer than 1% of training respondents")
    best = max(eligible, key=lambda row: (row["silhouette"], -row["davies_bouldin"], -row["k"]))
    selected_variant = best["variant"]
    selected_blocks = variants[selected_variant]
    selected_numeric = [column for part in selected_blocks.values() for column in part]
    selected_features = selected_numeric + CATEGORICAL
    model = models[(selected_variant, best["k"])]
    test_features = model.named_steps["preprocess"].transform(test[selected_features])
    test_labels = model.named_steps["kmeans"].predict(test_features)
    test_metrics = score(test_features, test_labels, sample_size=2000)
    test_metrics["cluster_sizes"] = np.bincount(test_labels, minlength=best["k"]).tolist()

    all_labels = model.predict(rows[selected_features])
    comparison = [max((item for item in eligible if item["variant"] == variant),
                      key=lambda item: (item["silhouette"], -item["davies_bouldin"], -item["k"]))
                  for variant in variants
                  if any(item["variant"] == variant for item in eligible)]
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    report = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "source_file": path.name, "source_sha256": digest,
        "source_gold_view": "main-db.gold.v_five_source_final_mart",
        "source_rows": len(source), "matched_source_rows": len(matched),
        "matched_rows": len(rows), "analysis_grain": "one_youth" if unique_youth else "matched_scenario",
        "collapsed_duplicate_rows": len(matched) - len(rows),
        "excluded_unmatched_rows": len(source) - len(matched),
        "distinct_youth": int(rows[KEY].nunique()),
        "age_distribution": {str(int(age)): int(count) for age, count in rows.drop_duplicates(KEY)["age_years"].value_counts().items()},
        "train_rows": len(train), "test_rows": len(test),
        "train_respondents": len(train_ids), "test_respondents": len(test_ids),
        "feature_columns": selected_features, "excluded_columns": EXCLUDED,
        "descriptive_only_columns": [column for column in PROFILE_COLUMNS if column not in selected_features],
        "numeric_columns": selected_numeric, "categorical_columns": CATEGORICAL,
        "display_categorical_columns": DISPLAY_CATEGORICAL,
        "missing_before": rows[selected_features].isna().sum().astype(int).to_dict(),
        "cohort_measures": {
            column: {"mean": round(float(rows[column].mean()), 4),
                     "std": round(float(rows[column].std()), 4),
                     "observed_rows": int(rows[column].notna().sum())}
            for column in selected_numeric
        },
        "explanation": "Matched scenarios are averaged to one row per youth before splitting. Eleven features include parent screen time, GHQ, and interruption response time/accuracy; these remain matched source-group averages, not individual measurements." if unique_youth else "Only rows matched to both Mendeley and interruption groups are modeled. The selected features are five numeric measures plus country and gender. Interruption measures are descriptive only.",
        "method": {"algorithm": "KMeans", "init": "k-means++", "n_init": 20,
                   "random_state": SEED, "k_values": k_values, "test_fraction": test_size,
                   "selection": "Highest training silhouette across predeclared feature variants and K, with every cluster representing >=1% or 20 distinct training youths; Davies–Bouldin breaks ties.",
                   "fit_weight": "one per distinct youth" if unique_youth else "inverse final-mart rows per youth; each youth totals 1",
                   "source_blocks": selected_blocks,
                   "block_weights": {source: round(1 / np.sqrt(len(columns)), 4)
                                     for source, columns in selected_blocks.items()} | {"categories": .5},
                   "train_silhouette_sample": min(2000, len(train)),
                   "test_silhouette_sample": min(2000, len(test))},
        "grid": [item for item in grid if item["variant"] == selected_variant],
        "variant_comparison": comparison, "selected_variant": selected_variant,
        "selected_k": best["k"], "train_metrics": best,
        "test_metrics": test_metrics, "profiles_scope": "one row per FL579 youth assigned by the training-fitted model" if unique_youth else "matched final-mart rows assigned by the training-fitted model",
        "clusters": profiles(rows, all_labels, selected_numeric, unique_youth), "q7_categories": Q7,
        "versions": {"python": sys.version.split()[0], "pandas": pd.__version__, "scikit_learn": sklearn.__version__},
        "limitations": [
            "Each cluster row represents one FL579 youth after averaging the matched scenarios." if unique_youth else "A cluster row is a youth × matched CRT tier × task combination, not a distinct person.",
            "The matched cohort currently contains age-18 youths only; ages 16–17 are outside this cross-source run.",
            "Averaging CRT tiers and interruption tasks can hide differences between scenarios." if unique_youth else "The same youth may appear in several clusters; per-cluster distinct youth counts cannot be summed.",
            "Matched parent, UKHLS, Mendeley and interruption values are group summaries from different people, not this youth's measurements.",
            "Q7 is external context, not a training feature; its within-cluster counts deduplicate youth.",
            "The source CSV has not been reconciled against the live SQL Server view.",
            "This model treats group-matched source measures as an integrated course assumption; it cannot verify that records belong to one person.",
        ],
    }
    output.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, output / "youth_kmeans_pipeline.joblib")
    (output / "cluster_summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
