"""Canonical V1 CSV layout and two final predictive feature sets."""

from config import COLUMNS, INTEGRATED_NUMERIC, TARGET, YOUTH_NOMINAL

NEW_FIELDS = ("youth_perceived_social_time_code", "youth_primary_social_reason_code")
SECOND_FIELDS = tuple(f"youth_q6b_{n}_selected" for n in range(1, 11)) + tuple(
    f"youth_q10_{n}_selected" for n in range(1, 14)
)
position = COLUMNS.index(TARGET) + 1
first = COLUMNS[:position] + NEW_FIELDS + COLUMNS[position:]
position = first.index("youth_primary_social_reason_code") + 1
MART_COLUMNS = first[:position] + SECOND_FIELDS + first[position:]
BASELINE = ("youth_social_media_hours",) + YOUTH_NOMINAL
PRIORITY2_INTEGRATED = BASELINE + NEW_FIELDS + SECOND_FIELDS + INTEGRATED_NUMERIC
assert len(MART_COLUMNS) == 55 and len(set(MART_COLUMNS)) == 55
