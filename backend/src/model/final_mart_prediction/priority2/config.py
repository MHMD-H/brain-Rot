"""Additional reasons and experiences, preserving the first feature group."""

from priority1.config import BASELINE, INTEGRATED_PRIORITY1, MART_COLUMNS as PRIORITY1_COLUMNS, NEW_FIELDS
from config import TARGET, INTEGRATED_NUMERIC

Q6B_FIELDS = tuple(f"youth_q6b_{n}_selected" for n in range(1, 11))
Q10_FIELDS = tuple(f"youth_q10_{n}_selected" for n in range(1, 14))
SECOND_FIELDS = Q6B_FIELDS + Q10_FIELDS
POSITION = PRIORITY1_COLUMNS.index("youth_primary_social_reason_code") + 1
MART_COLUMNS = PRIORITY1_COLUMNS[:POSITION] + SECOND_FIELDS + PRIORITY1_COLUMNS[POSITION:]
PRIORITY1 = BASELINE + NEW_FIELDS
PRIORITY2 = PRIORITY1 + SECOND_FIELDS
PRIORITY2_INTEGRATED = PRIORITY2 + INTEGRATED_NUMERIC
FEATURE_SETS = {"priority1": PRIORITY1, "priority2": PRIORITY2,
                "priority1_integrated": INTEGRATED_PRIORITY1,
                "priority2_integrated": PRIORITY2_INTEGRATED}
COMPARISON_PAIRS = (("priority1", "priority2", "priority2_minus_priority1"),
                    ("priority1_integrated", "priority2_integrated",
                     "priority2_integrated_minus_priority1_integrated"))
assert len(MART_COLUMNS) == 55 and len(set(MART_COLUMNS)) == 55 and TARGET in MART_COLUMNS
