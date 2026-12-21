"""Three approved feature blocks across the three all-youth representations."""
from config import INTEGRATED_NUMERIC
from .feature_contract import BASELINE, NEW_FIELDS, SECOND_FIELDS
from .schema import EXTRA_HOURS

YOUTH_EXPANDED = BASELINE + NEW_FIELDS + SECOND_FIELDS + EXTRA_HOURS
FEATURE_SETS = {
    "baseline": BASELINE,
    "youth_expanded": YOUTH_EXPANDED,
    "integrated": YOUTH_EXPANDED + INTEGRATED_NUMERIC,
}
