"""Five-class Q7 experiment with the first youth feature group."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import COLUMNS, INTEGRATED_NUMERIC, KEY, TARGET, YOUTH_NOMINAL

NEW_FIELDS = ("youth_perceived_social_time_code", "youth_primary_social_reason_code")
POSITION = COLUMNS.index(TARGET) + 1
MART_COLUMNS = COLUMNS[:POSITION] + NEW_FIELDS + COLUMNS[POSITION:]
BASELINE = ("youth_social_media_hours",) + YOUTH_NOMINAL
YOUTH_PRIORITY1 = BASELINE + NEW_FIELDS
INTEGRATED_PRIORITY1 = YOUTH_PRIORITY1 + INTEGRATED_NUMERIC
FEATURE_SETS = {"baseline": BASELINE, "priority1": YOUTH_PRIORITY1,
                "priority1_integrated": INTEGRATED_PRIORITY1}
CLASSES = (1, 2, 3, 4, 5)
CLASS_NAMES = {1: "very_positive", 2: "rather_positive", 3: "neutral",
               4: "rather_negative", 5: "very_negative"}
THREE_CLASS_MAP = {1: 1, 2: 1, 3: 2, 4: 3, 5: 3}
THREE_CLASS_NAMES = {1: "positive", 2: "neutral", 3: "negative"}
