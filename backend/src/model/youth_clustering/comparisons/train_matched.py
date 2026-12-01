"""Train and evaluate youth usage clusters from the exported final mart."""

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
from sklearn.metrics import davies_bouldin_score, silhouette_score
from sklearn.model_selection import ParameterGrid, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "preprocessing"))
from final_mart_preprocessor import DEFAULT_CSV, FinalMartPreprocessor, KEY, OUTCOME


OUTPUT = Path(__file__).resolve().parents[1] / "output"
SEED = 42
SOURCE_BLOCKS = {
    "youth": ["youth_social_media_hours"],
    "parent": ["parent_avg_perceived_impact_ordinal"],
    "ukhls": ["ukhls_avg_loneliness_score"],
    "mendeley": ["mendeley_avg_crt_score", "mendeley_avg_rspan_score"],
}
VARIANT_BLOCKS = {"chosen_seven": SOURCE_BLOCKS}
UNIQUE_BLOCKS = {
    "youth": ["youth_social_media_hours"],
    "parent": ["parent_avg_total_screen_hours", "parent_avg_perceived_impact_ordinal"],
    "ukhls": ["ukhls_avg_loneliness_score", "ukhls_avg_ghq_caseness_score"],
    "mendeley": ["mendeley_avg_crt_score", "mendeley_avg_rspan_score"],
    "interruption": ["interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta"],
}
NUMERIC = [column for block in SOURCE_BLOCKS.values() for column in block]
CATEGORICAL = ["country", "gender_group"]
ALL_NUMERIC = [column for block in UNIQUE_BLOCKS.values() for column in block]
DISPLAY_CATEGORICAL = ["country", "gender_group", "crt_performance_group", "interruption_task_code"]
FEATURES = NUMERIC + CATEGORICAL
DESCRIPTIVE_ONLY = [
    "age_years", "social_hours_band_start",
    "parent_response_count", "parent_avg_total_screen_hours",
    "ukhls_response_count", "ukhls_avg_ghq_caseness_score",
    "crt_performance_group", "mendeley_response_count",
    "interruption_task_code",
    "interruption_paired_task_count", "interruption_participant_count",
    "interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta",
    "rt_first_tertile_seconds", "rt_second_tertile_seconds",
    "parent_matched", "ukhls_matched", "mendeley_matched", "interruption_matched",
]
EXCLUDED = ["final_mart_id", KEY, "fl579_youth_respondent_id", OUTCOME]
PROFILE_COLUMNS = FEATURES + DESCRIPTIVE_ONLY
MEASURE_LABELS = {
    "youth_social_media_hours": "social-media hours",
    "parent_avg_total_screen_hours": "parent screen-time estimate",
    "parent_avg_perceived_impact_ordinal": "parent perceived impact score",
    "ukhls_avg_loneliness_score": "UKHLS loneliness mean",
    "ukhls_avg_ghq_caseness_score": "UKHLS GHQ mean",
    "mendeley_avg_crt_score": "Mendeley CRT mean",
    "mendeley_avg_rspan_score": "Mendeley Reading Span mean",
    "interruption_avg_post_rt_seconds": "post-interruption response time",
    "interruption_avg_accuracy_delta": "accuracy change",
}
Q7 = {
    "1": "Very positive", "2": "Rather positive", "3": "Neither positive nor negative",
    "4": "Rather negative", "5": "Very negative", "6": "Don't know",
    "missing": "Missing", "other": "Other or inapplicable",
}
BANDS = [0, 1, 2, 4, 6, 8, 24.000001]
BAND_LABELS = ["0–<1", "1–<2", "2–<4", "4–<6", "6–<8", "8–24"]


def source_rows(path):
    df = FinalMartPreprocessor(path).load()
    if df[[column for column in EXCLUDED if column != OUTCOME]].isna().any().any():
        raise ValueError("Missing row or respondent ID")
    for column in ALL_NUMERIC:
        df[column] = pd.to_numeric(df[column], errors="raise")
    if (df["age_years"].notna() & ~df["age_years"].between(16, 18)).any():
        raise ValueError("Unexpected age outside 16–18")
    if (df["youth_social_media_hours"].notna() &
            ~df["youth_social_media_hours"].between(0, 24)).any():
        raise ValueError("Unexpected school-day hours outside 0–24")
    if df["final_mart_id"].duplicated().any():
        raise ValueError("The final mart row ID must be unique")
    if (df.groupby(KEY)["fl579_youth_respondent_id"].nunique().max() != 1 or
            df.groupby("fl579_youth_respondent_id")[KEY].nunique().max() != 1):
        raise ValueError("Youth mart and source respondent IDs must match one-to-one")
    if df.groupby(KEY)[["age_years", "gender_group", "country",
                        "youth_social_media_hours", OUTCOME]].nunique(dropna=False).gt(1).any().any():
        raise ValueError("A youth's own attributes disagree across matched rows")
    return df.reset_index(drop=True)


def make_balanced_pipeline(blocks=SOURCE_BLOCKS):
    """Scale numeric source blocks and lightly weight one-hot context."""
    transforms = []
    weights = {}
    for source, columns in blocks.items():
        transforms.append((source, Pipeline([
            ("median", SimpleImputer(strategy="median", keep_empty_features=True)),
            ("scale", StandardScaler()),
        ]), columns))
        weights[source] = 1 / np.sqrt(len(columns))
    transforms.append(("categories", Pipeline([
        ("missing", SimpleImputer(strategy="constant", fill_value="Unknown")),
        ("one_hot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ]), CATEGORICAL))
    weights["categories"] = .5
    return ColumnTransformer(transforms, transformer_weights=weights)


def score(X, labels, sample_size=None):
    if len(np.unique(labels)) < 2:
        raise ValueError("K-Means produced fewer than two clusters")
    sample_size = min(sample_size or len(X), len(X))
    return {
        "silhouette": float(silhouette_score(
            X, labels, sample_size=sample_size, random_state=SEED)),
        "davies_bouldin": float(davies_bouldin_score(X, labels)),
    }


def q7_code(value):
    if pd.isna(value):
        return "missing"
    try:
        code = str(int(value))
    except (TypeError, ValueError):
        return "other"
    return code if code in Q7 else "other"


def feature_details(group):
    """Aggregate training and descriptive columns without exporting individual rows."""
    details = {}
    for column in PROFILE_COLUMNS:
        values = group[column].dropna()
        item = {"observed_rows": int(len(values)), "missing_rows": int(len(group) - len(values))}
        if column in DISPLAY_CATEGORICAL:
            top = values.value_counts()
            item["top_value"] = str(top.index[0]) if len(top) else None
            item["top_count"] = int(top.iloc[0]) if len(top) else 0
            item["category_counts"] = {str(name): int(count) for name, count in top.items()}
        else:
            item["mean"] = round(float(values.mean()), 4) if len(values) else None
            item["median"] = round(float(values.median()), 4) if len(values) else None
        details[column] = item
    return details


def profiles(rows, labels, measure_columns, unique_youth=False):
    assigned = rows.copy()
    assigned["cluster"] = labels
    overall = assigned[measure_columns].mean()
    spread = assigned[measure_columns].std().replace(0, np.nan)
    result = []
    for number, group in assigned.groupby("cluster", sort=True):
        youth = group.drop_duplicates(KEY).copy()
        youth["q7_code"] = youth[OUTCOME].map(q7_code)
        youth["hours_band"] = pd.cut(
            youth["youth_social_media_hours"], bins=BANDS, labels=BAND_LABELS,
            right=False, include_lowest=True,
        )
        age_counts = {str(age): int((youth["age_years"] == age).sum()) for age in (16, 17, 18)}
        median = float(youth["youth_social_media_hours"].median())
        differences = ((group[measure_columns].mean() - overall) / spread).abs().sort_values(ascending=False)
        leaders = [column for column in differences.index if pd.notna(differences[column])][:2]
        title = " / ".join(
            f"{'Higher' if group[column].mean() > overall[column] else 'Lower'} {MEASURE_LABELS[column]}"
            for column in leaders
        ) or "Similar source-measure averages"
        result.append({
            "id": int(number),
            "title": title,
            "description": (
                f"This pattern contains {len(group):,} {'one-row youth profiles' if unique_youth else 'matched mart rows'} from "
                f"{len(youth):,} distinct FL579 youths. Median reported school-day "
                f"social-media use is {median:.2f} hours. Its title names the two "
                "source measures that differ most from the matched-cohort average."
            ),
            "size": int(len(group)),
            "distinct_youth": int(len(youth)),
            "share_percent": round(100 * len(group) / len(assigned), 2),
            "mean_age": round(float(youth["age_years"].mean()), 2),
            "mean_hours": round(float(youth["youth_social_media_hours"].mean()), 2),
            "median_hours": round(median, 2),
            "age_counts": age_counts,
            "gender_counts": {str(k): int(v) for k, v in youth["gender_group"].fillna("Unknown").value_counts().items()},
            "hours_band_counts": {band: int((youth["hours_band"] == band).sum()) for band in BAND_LABELS},
            "q7_counts": {code: int((youth["q7_code"] == code).sum()) for code in Q7},
            "feature_details": feature_details(group),
        })
    return result


def one_row_per_youth(matched):
    """Collapse matched scenarios without choosing an arbitrary CRT tier or task."""
    changing_numeric = [
        "mendeley_response_count", "mendeley_avg_crt_score", "mendeley_avg_rspan_score",
        "interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta",
        "rt_first_tertile_seconds", "rt_second_tertile_seconds",
    ]
    changing_categories = ["crt_performance_group", "interruption_task_code"]
    stable = [column for column in PROFILE_COLUMNS
              if column not in changing_numeric + changing_categories]
    if matched.groupby(KEY)[stable].nunique(dropna=False).gt(1).any().any():
        raise ValueError("A purportedly stable youth attribute changes across matched scenarios")
    grouped = matched.groupby(KEY, sort=False)
    result = grouped.first().reset_index()
    means = grouped[changing_numeric].mean()
    for column in changing_numeric:
        result[column] = result[KEY].map(means[column])
    for column in changing_categories:
        distinct = grouped[column].nunique(dropna=False)
        result[column] = result[KEY].map(distinct).where(lambda count: count == 1, "Multiple")
        single = grouped[column].first()
        result[column] = result[column].where(result[column] == "Multiple", result[KEY].map(single))
    if result[KEY].duplicated().any() or len(result) != matched[KEY].nunique():
        raise AssertionError("The youth aggregation did not produce one row per respondent")
    return result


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--unique-youth", action="store_true", help="Average matched scenarios to one row per youth")
    parser.add_argument("--k-min", type=int, default=2)
    parser.add_argument("--k-max", type=int, default=10)
    args = parser.parse_args()
    result = run(args.path, args.output, range(args.k_min, args.k_max + 1), unique_youth=args.unique_youth)
    print(json.dumps({
        "source_rows": result["source_rows"], "distinct_youth": result["distinct_youth"],
        "train_rows": result["train_rows"], "test_rows": result["test_rows"],
        "selected_variant": result["selected_variant"], "selected_k": result["selected_k"],
        "train_silhouette": result["train_metrics"]["silhouette"],
        "test_silhouette": result["test_metrics"]["silhouette"],
    }, indent=2))


if __name__ == "__main__":
    main()
