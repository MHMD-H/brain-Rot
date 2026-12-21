"""One youth per row: stable answers plus means over distinct external units."""
import pandas as pd
from config import KEY

CRT_MEASURES = ("mendeley_avg_crt_score", "mendeley_avg_rspan_score")
TASK_MEASURES = ("interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta")
SCENARIO_FIELDS = {
    "final_mart_id", "crt_performance_group", "mendeley_response_count",
    *CRT_MEASURES, "interruption_task_code", "interruption_paired_task_count",
    "interruption_participant_count", *TASK_MEASURES,
    "rt_first_tertile_seconds", "rt_second_tertile_seconds",
}


def aggregate_youth(frame):
    stable = [c for c in frame if c not in SCENARIO_FIELDS]
    conflict = frame.groupby(KEY)[stable].nunique(dropna=False).gt(1).any()
    if conflict.any():
        raise ValueError(f"Conflicting stable youth fields: {list(conflict[conflict].index)}")
    result = frame[stable].drop_duplicates(KEY).set_index(KEY).sort_index()
    for units, measures in (
        (("crt_performance_group",), CRT_MEASURES),
        (("crt_performance_group", "interruption_task_code"), TASK_MEASURES),
    ):
        if frame.groupby([KEY, *units], dropna=False)[list(measures)].nunique(dropna=False).gt(1).any().any():
            raise ValueError(f"Inconsistent measures within {units}")
        distinct = frame[[KEY, *units, *measures]].drop_duplicates()
        means = distinct.groupby(KEY)[list(measures)].mean()
        result = result.join(means)
    return result.reset_index()


def experiment_frames(binary):
    from .selection import select_one_scenario
    return {
        "all_scenarios": binary.copy(), "all_youth": aggregate_youth(binary),
        "all_youth_single_scenario": select_one_scenario(binary),
    }


def repetition_summary(frame):
    counts = frame.groupby(KEY).size()
    return {
        "rows": len(frame), "youth": len(counts),
        "mean_rows_per_youth": float(counts.mean()), "median_rows_per_youth": float(counts.median()),
        "min_rows_per_youth": int(counts.min()), "max_rows_per_youth": int(counts.max()),
        "repeated_youth": int(counts.gt(1).sum()),
        "repeated_youth_percent": float(100 * counts.gt(1).mean()),
    }
