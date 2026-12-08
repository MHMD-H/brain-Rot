"""Clustering metrics and aggregate-only cluster descriptions."""

import numpy as np
import pandas as pd
from sklearn.metrics import davies_bouldin_score, silhouette_score

from .config import (
    BAND_LABELS, BANDS, DISPLAY_CATEGORICAL, KEY, MEASURE_LABELS,
    OUTCOME, PROFILE_COLUMNS, Q7, SEED,
)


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
