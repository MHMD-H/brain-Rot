"""Fixed feature and experiment definitions for the five-source and raw youth analysis."""

from pathlib import Path

KEY = "fl579_youth_respondent_id"
RAW_KEY = "uniqid"
TARGET = "youth_perceived_impact_ordinal"
RAW_TARGET = "q7"
FLAGS = ("parent_matched", "ukhls_matched", "mendeley_matched", "interruption_matched")
COLUMNS = (
    "final_mart_id", "fl579_youth_mart_id", KEY, "age_years", "country",
    "gender_group", "youth_social_media_hours", "social_hours_band_start", TARGET,
    "parent_response_count", "parent_avg_total_screen_hours", "parent_avg_perceived_impact_ordinal",
    "ukhls_response_count", "ukhls_avg_loneliness_score", "ukhls_avg_ghq_caseness_score",
    "crt_performance_group", "mendeley_response_count", "mendeley_avg_crt_score",
    "mendeley_avg_rspan_score", "interruption_task_code", "interruption_paired_task_count",
    "interruption_participant_count", "interruption_avg_post_rt_seconds",
    "interruption_avg_accuracy_delta", "rt_first_tertile_seconds", "rt_second_tertile_seconds",
    *FLAGS,
)
YOUTH_NUMERIC = ("youth_social_media_hours",)
YOUTH_NOMINAL = ("country", "gender_group")
INTEGRATED_NUMERIC = (
    "parent_avg_total_screen_hours", "ukhls_avg_loneliness_score",
    "ukhls_avg_ghq_caseness_score", "mendeley_avg_crt_score",
    "mendeley_avg_rspan_score", "interruption_avg_post_rt_seconds",
    "interruption_avg_accuracy_delta",
)
BASELINE = YOUTH_NUMERIC + YOUTH_NOMINAL
INTEGRATED = YOUTH_NUMERIC + INTEGRATED_NUMERIC + YOUTH_NOMINAL
MART_EXTENDED_NUMERIC = (
    "age_years", "youth_social_media_hours",
    "parent_avg_total_screen_hours", "parent_avg_perceived_impact_ordinal",
    "ukhls_avg_loneliness_score", "ukhls_avg_ghq_caseness_score",
    "mendeley_avg_crt_score", "mendeley_avg_rspan_score",
    "interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta",
    *FLAGS,
)
COHORTS = ("matched_age18", "final_mart_all_youth", "full_za9166_youth")
SEED = 42
TEST_FRACTION = .2
FOLDS = 3


def resolve_optional_path(explicit: str | Path | None, filenames: tuple[str, ...]) -> Path | None:
    """Resolve an input CSV from an explicit path or standard local/project folders."""
    if explicit is not None:
        candidate = Path(explicit)
        if not candidate.is_file():
            raise FileNotFoundError(candidate)
        return candidate

    repo_root = Path(__file__).resolve().parents[4]
    search_dirs = (
        Path.cwd(),
        Path(__file__).resolve().parent,
        repo_root / "data",
        Path.home() / "Downloads",
        Path.home() / "Downloads" / "factor",
    )
    for directory in search_dirs:
        for name in filenames:
            candidate = directory / name
            if candidate.is_file():
                return candidate
    return None


if __name__ == "__main__":
    import json
    print(json.dumps({
        "baseline_features": BASELINE,
        "integrated_features": INTEGRATED,
        "cohorts": COHORTS,
        "seed": SEED,
        "test_fraction": TEST_FRACTION,
        "cv_folds": FOLDS,
    }, indent=2))
