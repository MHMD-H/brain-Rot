"""Select one original scenario per youth without computing feature means."""
import hashlib
import json
from config import KEY

POLICY = "minimum SHA256 of [seed=42, original youth ID, CRT group, task]; no target or surrogate IDs"


def select_one_scenario(frame, seed=42):
    """A fixed-seed representative draw invariant to row order and surrogate IDs.

    Hash ranking distributes choices across scenario combinations rather than
    always taking the same CRT tier or first CSV row. It never consults Q7,
    feature scores, test labels, or model performance. Every result is an intact
    original row, not a synthetic averaged record.
    """
    units = [KEY, "crt_performance_group", "interruption_task_code"]
    if frame.duplicated(units).any():
        raise ValueError("Duplicate business scenario keys")
    result = frame.copy()
    keys = result[units].fillna("").astype(str)
    result["_selection_rank"] = [
        hashlib.sha256(json.dumps([seed, *row], separators=(",", ":")).encode()).hexdigest()
        for row in keys.itertuples(index=False, name=None)
    ]
    result = result.sort_values([KEY, "_selection_rank"]).drop_duplicates(KEY)
    return result.drop(columns="_selection_rank").reset_index(drop=True)
