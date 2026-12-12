"""Explicit V2 export contract with the original 55-column source prefix."""
from pathlib import Path
from .feature_contract import MART_COLUMNS

EXTRA_HOURS = (
    "youth_study_hours_school_day", "youth_messaging_hours_school_day",
    "youth_video_hours_school_day", "youth_gaming_hours_school_day",
    "youth_total_screen_hours_school_day", "youth_total_screen_hours_weekend",
    "youth_screen_weekend_minus_schoolday_hours",
)
V2_COLUMNS = MART_COLUMNS + EXTRA_HOURS
DEFAULT_INPUT = Path(r"C:\Users\moham_f78sqay\Desktop\converted\final-mart-V2.csv")
assert len(V2_COLUMNS) == 62
