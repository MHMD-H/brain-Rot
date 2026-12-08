"""Rebuild the Mendeley group join locally from the historical survey view.

The historical export is verified against its original pooled Mendeley groups
before recomputing gender-specific summaries. This does not execute SQL Server.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import KEY
from priority2.config import MART_COLUMNS

MENDELEY = ("crt_performance_group", "mendeley_response_count",
            "mendeley_avg_crt_score", "mendeley_avg_rspan_score")
INTERRUPTION = ("interruption_task_code", "interruption_paired_task_count",
                "interruption_participant_count", "interruption_avg_post_rt_seconds",
                "interruption_avg_accuracy_delta", "rt_first_tertile_seconds",
                "rt_second_tertile_seconds")


def build(prior_path, mendeley_path, output):
    prior_path, mendeley_path, output = map(Path, (prior_path, mendeley_path, output))
    old = pd.read_csv(prior_path, dtype={KEY: str}, low_memory=False)
    if tuple(old.columns) != MART_COLUMNS or old.final_mart_id.duplicated().any():
        raise ValueError("Expected the 55-column priority 2 historical export")
    # Older Gold export had no column names: the archived 13-column view projects
    # source ID, person ID, fact ID, respondent key, age, gender Code_1/Code_2,
    # MMI tier, daily social-media hours, RSPAN, CRT, workload, motivation, MMI.
    names = ("source_id", "source_person_id", "fact_id", "respondent_sk", "age_years",
             "gender_label", "mmi_tier", "usage_hours", "rspan", "crt", "workload",
             "motivation", "mmi")
    source = pd.read_csv(mendeley_path, header=None, names=names)
    if len(source.columns) != 13 or source.source_person_id.duplicated().any():
        raise ValueError("Expected distinct participants in the 13-column Mendeley export")
    source["gender_group"] = source.gender_label.map({"Code_1": "female", "Code_2": "male"})
    if source.gender_group.isna().any() or not source.age_years.eq(18).all():
        raise ValueError("Unrecognized Mendeley gender code or age")
    if not source.usage_hours.between(0, 24).all() or not source.crt.isin((0, 1, 2, 3)).all():
        raise ValueError("Unexpected Mendeley hours or CRT range")
    source["social_hours_band_start"] = np.floor(source.usage_hours).astype(int)
    source["crt_performance_group"] = source.crt.map({0: "low", 1: "low", 2: "medium", 3: "high"})

    def groups(keys):
        return source.groupby(keys, as_index=False).agg(
            mendeley_response_count=("source_person_id", "size"),
            mendeley_avg_crt_score=("crt", "mean"),
            mendeley_avg_rspan_score=("rspan", "mean"))

    pooled = groups(["age_years", "social_hours_band_start", "crt_performance_group"])
    previous_groups = old.loc[old.mendeley_matched.eq(1),
                              ["age_years", "social_hours_band_start", *MENDELEY]].drop_duplicates()
    check = previous_groups.merge(pooled, on=["age_years", "social_hours_band_start",
                                              "crt_performance_group"], validate="one_to_one",
                                  suffixes=("_old", "_source"), indicator=True)
    if len(check) != len(pooled) or not check._merge.eq("both").all():
        raise ValueError("Mendeley pooled grouping does not reconcile to prior export")
    for col in MENDELEY[1:]:
        if not np.allclose(check[f"{col}_old"], check[f"{col}_source"], atol=1e-4, rtol=0):
            raise ValueError(f"Historical Mendeley values disagree with source: {col}")

    stable = [c for c in old if c not in ("final_mart_id", *MENDELEY, *INTERRUPTION,
                                          "mendeley_matched", "interruption_matched")]
    if old.groupby(KEY)[stable].nunique(dropna=False).gt(1).any().any():
        raise ValueError("Conflicting stable youth fields in historical export")
    youth = old[stable].drop_duplicates(KEY).copy()
    by_gender = groups(["age_years", "gender_group", "social_hours_band_start",
                        "crt_performance_group"])
    result = youth.merge(by_gender, on=["age_years", "gender_group", "social_hours_band_start"],
                         how="left", validate="many_to_many", sort=False)
    task = old.loc[old.interruption_matched.eq(1),
                   ["crt_performance_group", *INTERRUPTION]].drop_duplicates()
    if task.groupby(["crt_performance_group", "interruption_task_code"])[list(INTERRUPTION[1:])].nunique().gt(1).any().any():
        raise ValueError("Conflicting interruption summaries for the same task/tier")
    result = result.merge(task, on="crt_performance_group", how="left", validate="many_to_many", sort=False)
    result["mendeley_matched"] = result.mendeley_response_count.notna().astype(int)
    result["interruption_matched"] = result.interruption_paired_task_count.notna().astype(int)
    result = result.sort_values(["fl579_youth_mart_id", "crt_performance_group",
                                 "interruption_task_code"], kind="stable", na_position="first")
    result.insert(0, "final_mart_id", np.arange(1, len(result) + 1))
    if result[KEY].nunique() != old[KEY].nunique() or result.groupby(KEY).size().lt(1).any():
        raise AssertionError("Youth lost in local join reconstruction")
    if result.loc[result.mendeley_matched.eq(0), list((*MENDELEY, *INTERRUPTION))].notna().any().any():
        raise AssertionError("Unmatched youth carries Mendeley or interruption data")
    output.parent.mkdir(parents=True, exist_ok=True)
    result[list(MART_COLUMNS)].to_csv(output, index=False)
    unique = result.drop_duplicates(KEY)
    audit = {"previous_sha256": hashlib.sha256(prior_path.read_bytes()).hexdigest(),
             "mendeley_sha256": hashlib.sha256(mendeley_path.read_bytes()).hexdigest(),
             "pooled_groups_reconciled": len(pooled), "mendeley_source_rows": len(source),
             "source_gender_counts": source.gender_group.value_counts().to_dict(),
             "rows_before": len(old), "rows_after": len(result),
             "youth_before": old[KEY].nunique(), "youth_after": unique[KEY].nunique(),
             "previous_matched_youth": int(old.drop_duplicates(KEY).mendeley_matched.sum()),
             "new_matched_youth": int(unique.mendeley_matched.sum()),
             "matched_youth_by_gender": unique.groupby("gender_group").mendeley_matched.sum().astype(int).to_dict(),
             "status": "reconstruction from historical Gold exports; SQL Server not executed"}
    output.with_suffix(".provenance.local.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    return audit


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prior", type=Path, required=True)
    parser.add_argument("--mendeley", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "output_priority2_gender_matched" / "local_gender_mart.csv")
    args = parser.parse_args()
    print(json.dumps(build(args.prior, args.mendeley, args.output), indent=2))
