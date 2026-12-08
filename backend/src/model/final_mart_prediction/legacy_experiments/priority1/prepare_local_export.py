"""Reconstruct only the two new source answers for a historical Gold CSV.

This is a local validation path until SQL Server exports the updated mart. The
source youth CSV must be the same ZA9166 release as the existing final mart.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import COLUMNS, KEY
from priority1.config import MART_COLUMNS

TIME = {"Too much": 1, "About the right amount": 2, "Too little": 3}
REASON = {label: i for i, label in enumerate([
    "Staying in contact with friends or family", "Entertainment",
    "Following the content of influencers or creators",
    "Following news or gathering information", "Expressing myself or sharing content",
    "Participating in online group discussions", "Getting likes, comments or followers",
    "Meeting new people", "I have nothing else to do"], 1)}


def build(final_path, youth_path, output):
    final_path, youth_path, output = map(Path, (final_path, youth_path, output))
    header = pd.read_csv(final_path, header=None, nrows=1, encoding="utf-8-sig")
    if header.shape[1] != len(COLUMNS):
        raise ValueError("Historical final mart must have exactly 30 columns")
    has_header = tuple(header.iloc[0].astype(str)) == COLUMNS
    old = pd.read_csv(final_path, header=0 if has_header else None, names=COLUMNS,
                      dtype={KEY: str}, encoding="utf-8-sig", low_memory=False)
    raw = pd.read_csv(youth_path, usecols=["uniqid", "q4_2", "q6a"],
                      dtype={"uniqid": str}, encoding="utf-8-sig", low_memory=False)
    if raw.uniqid.isna().any() or raw.uniqid.duplicated().any():
        raise ValueError("Missing or duplicate youth source IDs")
    if not set(old[KEY]).issubset(set(raw.uniqid)):
        raise ValueError("Final mart has youth IDs absent from the supplied ZA9166 source")
    if old.duplicated("final_mart_id").any():
        raise ValueError("Duplicate final-mart IDs")
    unexpected = set(raw.q4_2.dropna()) - set(TIME)
    if any("know" not in str(v).lower() for v in unexpected):
        raise ValueError(f"Unrecognized Q4_2 answers: {unexpected}")
    if not raw.q6a.dropna().map(lambda v: v in REASON or "know" in str(v).lower()).all():
        raise ValueError("Unrecognized Q6a source answer")
    raw = raw.set_index("uniqid")
    old["youth_perceived_social_time_code"] = old[KEY].map(raw.q4_2.map(TIME))
    old["youth_primary_social_reason_code"] = old[KEY].map(raw.q6a.map(REASON))
    if old.groupby(KEY)[["youth_perceived_social_time_code", "youth_primary_social_reason_code"]].nunique(dropna=False).gt(1).any().any():
        raise AssertionError("Source answer changed across scenarios of one youth")
    output.parent.mkdir(parents=True, exist_ok=True)
    old[list(MART_COLUMNS)].to_csv(output, index=False, header=True)
    summary = {"historical_export_sha256": hashlib.sha256(final_path.read_bytes()).hexdigest(),
               "youth_source_sha256": hashlib.sha256(youth_path.read_bytes()).hexdigest(),
               "rows": len(old), "distinct_youth": old[KEY].nunique(),
               "missing_q4_2_rows": int(old["youth_perceived_social_time_code"].isna().sum()),
               "missing_q6a_rows": int(old["youth_primary_social_reason_code"].isna().sum()),
               "status": "locally reconstructed from two source fields; not live SQL-validated"}
    output.with_suffix(".provenance.local.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--old-final", type=Path, required=True)
    parser.add_argument("--youth-source", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "output_priority1_five_class" / "local_reconstructed_mart.csv")
    a = parser.parse_args()
    print(json.dumps(build(a.old_final, a.youth_source, a.output), indent=2))
