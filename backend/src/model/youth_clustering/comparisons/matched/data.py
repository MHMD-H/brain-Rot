"""Load the Gold export and keep one row per linked youth when requested."""

import pandas as pd

from .config import ALL_NUMERIC, EXCLUDED, FinalMartPreprocessor, KEY, OUTCOME, PROFILE_COLUMNS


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
