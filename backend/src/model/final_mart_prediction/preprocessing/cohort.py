"""Binary Q7 cohort and three all-youth analytical experiments."""
from config import FLAGS, TARGET

BINARY_MAP = {1: 1, 2: 1, 4: 2, 5: 2}
EXPERIMENTS = ("all_scenarios", "all_youth", "all_youth_single_scenario")


def add_linkage(frame):
    result = frame.copy()
    result["_fully_matched"] = result[list(FLAGS)].eq(1).all(axis=1)
    result["_linkage_pattern"] = result[list(FLAGS)].astype(int).astype(str).agg("".join, axis=1)
    return result


def binary_cohort(frame):
    result = add_linkage(frame)
    result = result.loc[result[TARGET].isin(BINARY_MAP)].copy()
    result["_binary_target"] = result[TARGET].map(BINARY_MAP).astype(int)
    return result
