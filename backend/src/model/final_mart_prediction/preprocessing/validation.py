"""Validate V2 without modifying source files or dropping observations."""
import numpy as np
from config import KEY, TARGET, FLAGS
from data import FinalMartData
from .schema import V2_COLUMNS, EXTRA_HOURS, DEFAULT_INPUT


def load_v2(path=DEFAULT_INPUT):
    loader = FinalMartData(path, columns=V2_COLUMNS)
    frame = loader.load()
    for column in EXTRA_HOURS:
        s = frame[column]
        low = -24 if column == EXTRA_HOURS[-1] else 0
        if (s.notna() & ~s.between(low, 24)).any():
            raise ValueError(f"Out-of-range V2 hours: {column}")
        if frame.groupby(KEY)[column].nunique(dropna=False).gt(1).any():
            raise ValueError(f"Conflicting youth values: {column}")
    school, weekend, delta = (frame[c] for c in EXTRA_HOURS[-3:])
    if not delta.isna().eq(school.isna() | weekend.isna()).all():
        raise ValueError("Weekend delta missingness violates the source rule")
    valid = delta.notna()
    if not np.allclose(delta[valid], weekend[valid] - school[valid], atol=0.00011, rtol=0):
        raise ValueError("Weekend delta arithmetic mismatch")
    if frame.duplicated([KEY, "crt_performance_group", "interruption_task_code"]).any():
        raise ValueError("Duplicate youth / CRT-group / task scenario")
    for flag, measure in zip(FLAGS, (
        "parent_avg_total_screen_hours", "ukhls_avg_loneliness_score",
        "mendeley_avg_crt_score", "interruption_avg_post_rt_seconds",
    )):
        if not frame[flag].eq(1).eq(frame[measure].notna()).all():
            raise ValueError(f"Match flag inconsistent with measure: {flag}")
        if frame.groupby(KEY)[flag].nunique(dropna=False).gt(1).any():
            raise ValueError(f"Youth has mixed linkage status: {flag}")
    if frame[TARGET].notna().any() and not frame[TARGET].dropna().isin([1, 2, 3, 4, 5]).all():
        raise ValueError("Unexpected cleaned Q7 code")
    frame[KEY] = frame[KEY].astype(str)
    return loader, frame, loader.audit(frame)
