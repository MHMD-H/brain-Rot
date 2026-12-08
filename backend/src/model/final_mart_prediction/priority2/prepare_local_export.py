"""Attach verified ZA9166 multi-select answers to the prior local mart export.

The result validates a local experiment, not deployment of the updated SQL view.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import KEY
from priority1.config import MART_COLUMNS as PRIOR_COLUMNS
from priority2.config import MART_COLUMNS, SECOND_FIELDS


def build(prior_path, youth_path, output):
    prior_path, youth_path, output = map(Path, (prior_path, youth_path, output))
    previous = pd.read_csv(prior_path, dtype={KEY: str}, low_memory=False)
    if tuple(previous.columns) != PRIOR_COLUMNS or previous.final_mart_id.duplicated().any():
        raise ValueError("Expected the unique-row, 32-column priority 1 mart export")
    source_names = [field.replace("youth_", "").replace("_selected", "") for field in SECOND_FIELDS]
    raw = pd.read_csv(youth_path, usecols=["uniqid", *source_names], dtype={"uniqid": str},
                      low_memory=False)
    if raw.uniqid.isna().any() or raw.uniqid.duplicated().any():
        raise ValueError("Missing or duplicate source youth ID")
    if not set(previous[KEY]).issubset(set(raw.uniqid)):
        raise ValueError("Source release does not contain every mart youth")
    mapping = {"Selected": 1, "Not Selected": 0, "1": 1, "0": 0, 1: 1, 0: 0}
    raw = raw.set_index("uniqid")
    for source, field in zip(source_names, SECOND_FIELDS):
        invalid = set(raw[source].dropna().unique()) - set(mapping)
        if invalid:
            raise ValueError(f"Unknown answer for {source}: {invalid}")
        previous[field] = previous[KEY].map(raw[source].map(mapping))
    if previous.groupby(KEY)[list(SECOND_FIELDS)].nunique(dropna=False).gt(1).any().any():
        raise ValueError("Youth answers differ between joined scenarios")
    output.parent.mkdir(parents=True, exist_ok=True)
    previous[list(MART_COLUMNS)].to_csv(output, index=False)
    audit = {"priority1_export_sha256": hashlib.sha256(prior_path.read_bytes()).hexdigest(),
             "youth_source_sha256": hashlib.sha256(youth_path.read_bytes()).hexdigest(),
             "rows": len(previous), "unique_youth": int(previous[KEY].nunique()),
             "missing_by_feature": {c: int(previous[c].isna().sum()) for c in SECOND_FIELDS},
             "selected_by_feature_unique_youth": {
                 c: int(previous.drop_duplicates(KEY)[c].eq(1).sum()) for c in SECOND_FIELDS},
             "status": "local reconstruction only; live Gold SQL not validated"}
    output.with_suffix(".provenance.local.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    return audit


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prior", type=Path, required=True)
    parser.add_argument("--youth-source", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "output_priority2_three_class" / "local_reconstructed_mart.csv")
    args = parser.parse_args()
    print(json.dumps(build(args.prior, args.youth_source, args.output), indent=2))
