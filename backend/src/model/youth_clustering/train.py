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
from sklearn.metrics import davies_bouldin_score, silhouette_score
from sklearn.model_selection import ParameterGrid, train_test_split
from sklearn.pipeline import Pipeline

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "preprocessing"))
from final_mart_preprocessor import DEFAULT_CSV, FinalMartPreprocessor, KEY, OUTCOME, make_pipeline


OUTPUT = Path(__file__).with_name("output")
SEED = 42
NUMERIC = ["age_years", "youth_social_media_hours"]
CATEGORICAL = ["gender_group"]
FEATURES = NUMERIC + CATEGORICAL
Q7 = {
    "1": "Very positive", "2": "Rather positive", "3": "Neither positive nor negative",
    "4": "Rather negative", "5": "Very negative", "6": "Don't know",
    "missing": "Missing", "other": "Other or inapplicable",
}
BANDS = [0, 1, 2, 4, 6, 8, 24.000001]
BAND_LABELS = ["0–<1", "1–<2", "2–<4", "4–<6", "6–<8", "8–24"]


def source_youth(path):
    df = FinalMartPreprocessor(path).load()
    if df[KEY].isna().any():
        raise ValueError("Missing youth ID")
    if df.groupby(KEY)[FEATURES + [OUTCOME, "country"]].nunique(dropna=False).gt(1).any().any():
        raise ValueError("Repeated youth rows disagree on youth attributes or Q7")
    youth = df.drop_duplicates(KEY).copy()
    for column in NUMERIC:
        youth[column] = pd.to_numeric(youth[column], errors="raise")
    if (youth["age_years"].notna() & ~youth["age_years"].between(16, 18)).any():
        raise ValueError("Unexpected age outside 16–18")
    if (youth["youth_social_media_hours"].notna() &
            ~youth["youth_social_media_hours"].between(0, 24)).any():
        raise ValueError("Unexpected school-day hours outside 0–24")
    return df, youth.reset_index(drop=True)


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


def profiles(youth, labels):
    people = youth.copy()
    people["cluster"] = labels
    people["q7_code"] = people[OUTCOME].map(q7_code)
    people["hours_band"] = pd.cut(
        people["youth_social_media_hours"], bins=BANDS, labels=BAND_LABELS,
        right=False, include_lowest=True,
    )
    low, high = people["youth_social_media_hours"].quantile([1 / 3, 2 / 3])
    result = []
    for number, group in people.groupby("cluster", sort=True):
        age_counts = {str(age): int((group["age_years"] == age).sum()) for age in (16, 17, 18)}
        median = float(group["youth_social_media_hours"].median())
        level = "lower" if median < low else "higher" if median > high else "middle"
        major_age = max(age_counts, key=age_counts.get)
        age_phrase = f"age {major_age}" if age_counts[major_age] / len(group) >= .95 else "mixed ages"
        genders = group["gender_group"].fillna("Unknown").value_counts()
        gender_phrase = (str(genders.index[0]).replace("_", " ")
                         if genders.iloc[0] / len(group) >= .95 else "mixed gender responses")
        result.append({
            "id": int(number),
            "title": f"{age_phrase}, {gender_phrase} · {median:.2f} median hours",
            "description": (
                f"This cluster is {age_phrase} with {gender_phrase}. Its median reported "
                f"school-day social-media duration is {median:.2f} hours ({level} relative "
                "to the full youth cohort). It is not a health category."
            ),
            "size": int(len(group)),
            "share_percent": round(100 * len(group) / len(people), 2),
            "mean_age": round(float(group["age_years"].mean()), 2),
            "mean_hours": round(float(group["youth_social_media_hours"].mean()), 2),
            "median_hours": round(median, 2),
            "age_counts": age_counts,
            "gender_counts": {str(k): int(v) for k, v in group["gender_group"].fillna("Unknown").value_counts().items()},
            "hours_band_counts": {band: int((group["hours_band"] == band).sum()) for band in BAND_LABELS},
            "q7_counts": {code: int((group["q7_code"] == code).sum()) for code in Q7},
        })
    return result


def run(path=DEFAULT_CSV, output=OUTPUT, k_values=range(2, 11), test_size=.2):
    path, output = Path(path), Path(output)
    source, youth = source_youth(path)
    if not 0 < test_size < 1:
        raise ValueError("test_size must be between zero and one")
    train_idx, test_idx = train_test_split(
        np.arange(len(youth)), test_size=test_size, random_state=SEED,
        stratify=youth["age_years"] if youth["age_years"].notna().all() else None,
    )
    train, test = youth.iloc[train_idx], youth.iloc[test_idx]
    if set(train[KEY]) & set(test[KEY]):
        raise AssertionError("Respondent leaked across the train/test split")
    k_values = sorted({int(k) for k in k_values})
    if not k_values or k_values[0] < 2 or k_values[-1] >= len(train):
        raise ValueError("K values must be between 2 and the training row count")

    # Fit each candidate on training respondents only. The held-out set is not
    # transformed or scored until the winning K has been chosen.
    grid = []
    models = {}
    for params in ParameterGrid({"n_clusters": k_values}):
        k = params["n_clusters"]
        model = Pipeline([
            ("preprocess", make_pipeline(NUMERIC, CATEGORICAL)),
            ("kmeans", KMeans(n_clusters=k, init="k-means++", n_init=20, random_state=SEED)),
        ])
        labels = model.fit_predict(train[FEATURES])
        transformed = model.named_steps["preprocess"].transform(train[FEATURES])
        metrics = score(transformed, labels, sample_size=2000)
        sizes = np.bincount(labels, minlength=k).tolist()
        grid.append({"k": k, **metrics, "inertia": float(model.named_steps["kmeans"].inertia_),
                     "cluster_sizes": sizes, "smallest_cluster": min(sizes)})
        models[k] = model
    eligible = [row for row in grid if row["smallest_cluster"] >= max(20, len(train) * .01)]
    if not eligible:
        raise ValueError("All candidate K values created clusters smaller than 1% of training")
    best = max(eligible, key=lambda row: (row["silhouette"], -row["davies_bouldin"], -row["k"]))
    model = models[best["k"]]
    test_features = model.named_steps["preprocess"].transform(test[FEATURES])
    test_labels = model.named_steps["kmeans"].predict(test_features)
    test_metrics = score(test_features, test_labels, sample_size=2000)
    test_metrics["cluster_sizes"] = np.bincount(test_labels, minlength=best["k"]).tolist()

    all_labels = model.predict(youth[FEATURES])
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    report = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "source_file": path.name, "source_sha256": digest,
        "source_gold_view": "main-db.gold.v_five_source_final_mart",
        "source_rows": len(source), "distinct_youth": len(youth),
        "train_rows": len(train), "test_rows": len(test),
        "feature_columns": FEATURES, "descriptive_only_columns": ["country", OUTCOME],
        "missing_before": youth[FEATURES].isna().sum().astype(int).to_dict(),
        "explanation": "One FL579 youth per row; other-study group matches are excluded from clustering.",
        "method": {"algorithm": "KMeans", "init": "k-means++", "n_init": 20,
                   "random_state": SEED, "k_values": k_values, "test_fraction": test_size,
                   "selection": "Highest training silhouette among K with every cluster >=1% or 20 respondents; Davies–Bouldin breaks ties.",
                   "train_silhouette_sample": min(2000, len(train)),
                   "test_silhouette_sample": min(2000, len(test))},
        "grid": grid, "selected_k": best["k"], "train_metrics": best,
        "test_metrics": test_metrics, "profiles_scope": "all youth assigned by the training-fitted model",
        "clusters": profiles(youth, all_labels), "q7_categories": Q7,
        "versions": {"python": sys.version.split()[0], "pandas": pd.__version__, "scikit_learn": sklearn.__version__},
        "limitations": [
            "Profiles describe self-reported school-day use, not health or causation.",
            "Q7 is external context, not a training feature; its percentages are unweighted.",
            "The source CSV has not been reconciled against the live SQL Server view.",
            "Source studies contain different people; this model only clusters distinct FL579 youth.",
            "The chosen groups may be driven mainly by discrete age and gender indicators; a high Silhouette alone does not establish distinct usage behaviors.",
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
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--k-min", type=int, default=2)
    parser.add_argument("--k-max", type=int, default=10)
    args = parser.parse_args()
    result = run(args.path, args.output, range(args.k_min, args.k_max + 1))
    print(json.dumps({
        "source_rows": result["source_rows"], "distinct_youth": result["distinct_youth"],
        "train_rows": result["train_rows"], "test_rows": result["test_rows"],
        "selected_k": result["selected_k"], "train_silhouette": result["train_metrics"]["silhouette"],
        "test_silhouette": result["test_metrics"]["silhouette"],
    }, indent=2))


if __name__ == "__main__":
    main()
