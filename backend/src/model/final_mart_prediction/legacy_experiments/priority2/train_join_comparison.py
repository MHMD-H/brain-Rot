"""Evaluate old and gender-aware group values on the same eligible youths.

Run after train.py finishes on the gender-aware local mart. The new split IDs
determine the exact evaluation cohort; neither comparator reuses test labels
during training, preprocessing or hyperparameter search.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd
import numpy as np
import joblib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import KEY
from data import FinalMartData
from priority1.config import NEW_FIELDS, THREE_CLASS_MAP
from priority1.train import bootstrap_difference, run
from priority2.config import MART_COLUMNS, PRIORITY2_INTEGRATED, SECOND_FIELDS


def compare(old_path, after_dir, output):
    old_path, after_dir, output = map(Path, (old_path, after_dir, output))
    split = json.loads((after_dir / "split_ids.local.json").read_text(encoding="utf-8"))
    keys = set(split["train"] + split["test"])
    if len(keys) != len(split["train"]) + len(split["test"]):
        raise ValueError("Repeated youth in after-join split")
    old = pd.read_csv(old_path, dtype={KEY: str}, low_memory=False)
    if tuple(old.columns) != MART_COLUMNS:
        raise ValueError("Historical before-join mart has the wrong schema")
    subset = old[old[KEY].isin(keys)]
    if subset[KEY].nunique() != len(keys):
        raise ValueError("After-join youth is missing in historical before-join export")
    if subset["mendeley_matched"].ne(1).any() or subset["interruption_matched"].ne(1).any():
        raise ValueError("Historical comparator lacks prior integrated groups")
    output.mkdir(parents=True, exist_ok=True)
    path = output / "old_mart_same_cohort.csv"
    subset.to_csv(path, index=False)
    previous_audit = output / "before_join" / "run_audit.local.json"
    if previous_audit.exists() and (output / "before_join" / "split_ids.local.json").exists():
        report = json.loads(previous_audit.read_text(encoding="utf-8"))
        if report["input_sha256"] != hashlib.sha256(path.read_bytes()).hexdigest():
            raise ValueError("Cached before-join model used a different source export")
    else:
        report = run(path, output / "before_join", labels="three",
                     feature_sets={"priority2_integrated": PRIORITY2_INTEGRATED},
                     mart_columns=MART_COLUMNS, nominal_fields=NEW_FIELDS + SECOND_FIELDS,
                     comparison_pairs=(), experiment_name="old Mendeley join, same cohort")
    before_ids = json.loads((output / "before_join" / "split_ids.local.json").read_text(encoding="utf-8"))
    if before_ids != split:
        raise AssertionError("Before/after comparison did not use exactly the same train/test youth IDs")
    new_path = output / "local_gender_mart.csv"
    if not new_path.exists():
        raise FileNotFoundError("Expected the gender-aware source mart beside the comparison output")
    def test_rows(input_path):
        loader = FinalMartData(input_path, columns=MART_COLUMNS, feature_columns=PRIORITY2_INTEGRATED)
        matched, _ = loader.select_cohort(loader.load())
        youths, _ = loader.aggregate_youth(matched)
        eligible, _ = loader.select_features(youths)
        eligible[KEY] = eligible[KEY].astype(str)
        return eligible.set_index(KEY).loc[split["test"]].reset_index()

    before_test, after_test = test_rows(path), test_rows(new_path)
    if not before_test["youth_perceived_impact_ordinal"].equals(after_test["youth_perceived_impact_ordinal"]):
        raise AssertionError("Q7 changed between before and after join")
    y = after_test["youth_perceived_impact_ordinal"].map(THREE_CLASS_MAP).to_numpy(dtype=int)
    deltas = {}
    new_audit = json.loads((after_dir / "run_audit.local.json").read_text(encoding="utf-8"))
    for model in ("ordinal_logistic", "ogboost", "catboost"):
        name = f"{model}_priority2_integrated"
        before_model = joblib.load(output / "before_join" / f"{name}.local.joblib")
        after_model = joblib.load(after_dir / f"{name}.local.joblib")
        shift = 1 if model == "ogboost" else 0
        before_pred = np.asarray(before_model.predict(before_test[list(PRIORITY2_INTEGRATED)])).ravel().astype(int) + shift
        after_pred = np.asarray(after_model.predict(after_test[list(PRIORITY2_INTEGRATED)])).ravel().astype(int) + shift
        deltas[model] = bootstrap_difference(y, before_pred, after_pred, (1, 2, 3))
    audit = {"old_input_sha256": hashlib.sha256(old_path.read_bytes()).hexdigest(),
             "old_same_cohort_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
             "train_youth": len(split["train"]), "test_youth": len(split["test"]),
             "exact_split_match": True,
             "after_join_integrated": {
                 model: new_audit["experiments"][f"{model}_priority2_integrated"]["test"]
                 for model in ("ordinal_logistic", "ogboost", "catboost")},
             "after_minus_before_integrated": deltas,
             "before_join_integrated": {
                 model: report["experiments"][f"{model}_priority2_integrated"]["test"]
                 for model in ("ordinal_logistic", "ogboost", "catboost")}}
    (output / "paired_comparison.local.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    return audit


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--old", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "output_priority2_gender_matched")
    args = parser.parse_args()
    audit = compare(args.old, args.after, args.output)
    print(f"Same youths and split: {audit['train_youth']} train, {audit['test_youth']} test")
