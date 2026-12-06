"""Feature lists, labels, and output location."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "preprocessing"))
from final_mart_preprocessor import DEFAULT_CSV, FinalMartPreprocessor, KEY, OUTCOME

OUTPUT = Path(__file__).resolve().parents[2] / "output"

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
