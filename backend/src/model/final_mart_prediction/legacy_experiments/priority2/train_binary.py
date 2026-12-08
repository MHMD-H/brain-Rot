"""Binary Q7 sensitivity: exclude neutral, compare one row with all scenarios.

Original 1/2 -> positive (1), 4/5 -> negative (2). Original 3 and
missing/inapplicable outcomes are excluded, never reassigned.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import KEY, TARGET
from data import FinalMartData
from preprocessing import make_preprocessor, numeric_distribution
from priority1.config import BASELINE, NEW_FIELDS
from priority1.train import bootstrap_difference
from priority2.config import MART_COLUMNS, SECOND_FIELDS, PRIORITY1, PRIORITY2, PRIORITY2_INTEGRATED
from priority2.train_repeated import metrics, model_grid, youth_predictions

BINARY_MAP = {1: 1, 2: 1, 4: 2, 5: 2}
CLASSES = (1, 2)
SEED = 42
SETS = {"baseline": BASELINE, "priority1": PRIORITY1, "priority2": PRIORITY2,
        "priority2_integrated": PRIORITY2_INTEGRATED}


def run(path, output, algorithms=("ordinal_logistic", "ogboost", "catboost"),
        policies=("one_row", "all_scenarios"), feature_sets=None):
    path, output = map(Path, (path, output))
    feature_sets = SETS if feature_sets is None else feature_sets
    if not set(policies).issubset({"one_row", "all_scenarios"}) or not policies:
        raise ValueError("Unknown training row policy")
    data = FinalMartData(path, columns=MART_COLUMNS, feature_columns=PRIORITY2_INTEGRATED)
    source = data.load()
    matched, stages = data.select_cohort(source)
    rows = matched.loc[matched[TARGET].isin(BINARY_MAP)].copy()
    rows[KEY] = rows[KEY].astype(str)
    if rows.groupby(KEY)[TARGET].nunique(dropna=False).gt(1).any():
        raise ValueError("Conflicting original Q7 for a youth")
    unique, aggregation = data.aggregate_youth(rows)
    unique[KEY] = unique[KEY].astype(str)
    train_youth, test_youth = train_test_split(unique, test_size=.2, random_state=SEED,
                                                stratify=unique[TARGET])
    train_ids, test_ids = set(train_youth[KEY]), set(test_youth[KEY])
    if train_ids & test_ids:
        raise AssertionError("Youth leaked across the outer split")
    youth_train = train_youth.sort_values(KEY)
    stratified = StratifiedKFold(n_splits=3, shuffle=True, random_state=SEED)
    folds = []
    for a, b in stratified.split(youth_train, youth_train[TARGET]):
        a_ids, b_ids = set(youth_train.iloc[a][KEY]), set(youth_train.iloc[b][KEY])
        if a_ids & b_ids:
            raise AssertionError("Youth leaked across a CV fold")
        folds.append((a_ids, b_ids))
    output.mkdir(parents=True, exist_ok=True)
    audit_path = output / "run_audit.local.json"
    audit = {"input_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
             "source_reconciled_to_live_gold": False,
             "original_q7_to_binary": BINARY_MAP,
             "class_names": {1: "positive", 2: "negative"},
             "excluded_neutral_youth": int(matched.drop_duplicates(KEY)[TARGET].eq(3).sum()),
             "excluded_missing_or_other_youth": int((~matched.drop_duplicates(KEY)[TARGET].isin((*BINARY_MAP, 3))).sum()),
             "eligible_youth": len(unique), "eligible_rows": len(rows),
             "train_youth": len(train_ids), "test_youth": len(test_ids),
             "train_rows": int(rows[KEY].isin(train_ids).sum()),
             "test_rows": int(rows[KEY].isin(test_ids).sum()),
             "cohort_stages": stages, "one_row_aggregation": aggregation,
             "experiments": {}, "comparisons": {},
             "limitations": ["Binary Q7 removes neutral respondents; scores are not directly comparable with the three-class task.",
                             "Repeated scenario rows are correlated within youth, and youths with more rows influence training more.",
                             "Independent study group averages are not observed measures of these FL579 youths.",
                             "Mendeley gender mapping and local Gold reconstruction await source/live SQL validation."]}
    if audit_path.exists():
        checkpoint = json.loads(audit_path.read_text(encoding="utf-8"))
        if checkpoint["input_sha256"] != audit["input_sha256"]:
            raise ValueError("Existing binary checkpoint has a different input")
        split = json.loads((output / "split_ids.local.json").read_text(encoding="utf-8"))
        if set(split["train"]) != train_ids or set(split["test"]) != test_ids:
            raise ValueError("Existing binary checkpoint has a different youth split")
        audit["experiments"] = checkpoint["experiments"]
        audit["comparisons"] = checkpoint["comparisons"]
    (output / "split_ids.local.json").write_text(json.dumps({
        "train": sorted(train_ids), "test": sorted(test_ids)}, indent=2), encoding="utf-8")
    predictions = {}
    for policy in policies:
        full = unique if policy == "one_row" else rows
        train = full.loc[full[KEY].isin(train_ids)].copy()
        test = full.loc[full[KEY].isin(test_ids)].copy()
        for algorithm in algorithms:
            for name, columns in feature_sets.items():
                experiment = f"{algorithm}_{name}_{policy}"
                cols = list(columns)
                if experiment in audit["experiments"] and (output / f"{experiment}.local.joblib").exists():
                    continue
                nominal = [c for c in NEW_FIELDS + SECOND_FIELDS if c in cols]
                numeric = [c for c in cols if c not in (*nominal, "country", "gender_group")]
                distribution = numeric_distribution(train, numeric)
                for info in distribution.values():
                    info["imputation"] = "median"
                prep = make_preprocessor(distribution, scale=algorithm == "ordinal_logistic",
                                         nominal_questions=nominal,
                                         spline_columns=("youth_social_media_hours",) if algorithm == "ordinal_logistic" else ())
                estimator, candidates, shift = model_grid(algorithm, n_classes=2)
                scores = []
                for params in candidates:
                    validation = []
                    for fold_train, fold_val in folds:
                        a = train.loc[train[KEY].isin(fold_train)]
                        b = train.loc[train[KEY].isin(fold_val)]
                        pipe = Pipeline([("preprocess", clone(prep)), ("model", clone(estimator))])
                        pipe.set_params(**params)
                        pipe.fit(a[cols], a[TARGET].map(BINARY_MAP).to_numpy(dtype=int) - shift)
                        _, actual, predicted = youth_predictions(b, pipe.predict_proba(b[cols]), BINARY_MAP)
                        validation.append(metrics(actual, predicted, CLASSES)["macro_f1"])
                    scores.append({"parameters": params, "fold_youth_macro_f1": validation,
                                   "mean_youth_macro_f1": float(np.mean(validation))})
                best = max(scores, key=lambda s: s["mean_youth_macro_f1"])
                fitted = Pipeline([("preprocess", clone(prep)), ("model", clone(estimator))])
                fitted.set_params(**best["parameters"])
                fitted.fit(train[cols], train[TARGET].map(BINARY_MAP).to_numpy(dtype=int) - shift)
                ids, actual, predicted = youth_predictions(test, fitted.predict_proba(test[cols]), BINARY_MAP)
                row_predicted = np.asarray(fitted.predict(test[cols])).ravel().astype(int) + shift
                audit["experiments"][experiment] = {
                    "features": cols, "selected_parameters": best["parameters"], "cv_candidates": scores,
                    "model_converged": getattr(fitted.named_steps["model"], "converged_", None),
                    "youth_test": metrics(actual, predicted, CLASSES),
                    "row_test_diagnostic": metrics(test[TARGET].map(BINARY_MAP).to_numpy(dtype=int), row_predicted, CLASSES)}
                joblib.dump(fitted, output / f"{experiment}.local.joblib")
                audit_path.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    # Align per-youth predictions across the two fitted training policies.
    for algorithm in algorithms:
        for name, columns in feature_sets.items():
            if set(policies) != {"one_row", "all_scenarios"}:
                continue
            key = f"{algorithm}_{name}"
            aligned = []
            for policy, frame in (("one_row", unique), ("all_scenarios", rows)):
                frame = frame.loc[frame[KEY].isin(test_ids)]
                model = joblib.load(output / f"{key}_{policy}.local.joblib")
                ids, actual, predicted = youth_predictions(frame, model.predict_proba(frame[list(columns)]), BINARY_MAP)
                aligned.append((ids, actual, predicted))
            if aligned[0][0] != aligned[1][0] or not np.array_equal(aligned[0][1], aligned[1][1]):
                raise AssertionError("Training-policy comparison does not use identical test youths")
            audit["comparisons"][key] = bootstrap_difference(aligned[0][1], aligned[0][2], aligned[1][2], CLASSES)
    audit_path.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    lines = ["# Q7 positive versus negative; neutral excluded", "",
             f"{len(unique)} eligible youths; {len(train_ids)} train and {len(test_ids)} test.",
             f"{len(rows)} linked scenario rows; the same youth IDs in both training policies.", "",
             "| Model and features | One-row youth macro F1 / accuracy | Repeated-row youth macro F1 / accuracy |",
             "| --- | ---: | ---: |"]
    for algorithm in algorithms:
        for name in feature_sets:
            key = f"{algorithm}_{name}"
            a = audit["experiments"].get(f"{key}_one_row", {}).get("youth_test")
            b = audit["experiments"].get(f"{key}_all_scenarios", {}).get("youth_test")
            left = f"{a['macro_f1']:.3f} / {a['accuracy']:.3f}" if a else "—"
            right = f"{b['macro_f1']:.3f} / {b['accuracy']:.3f}" if b else "—"
            lines.append(f"| {key} | {left} | {right} |")
    lines.extend(["", "Primary test metrics count distinct youths, not scenario rows.",
                  "Local reconstructed Gold data; live SQL reconciliation pending."])
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return audit


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "output_priority2_binary")
    parser.add_argument("--algorithm", choices=("all", "ordinal_logistic", "ogboost", "catboost"), default="all")
    args = parser.parse_args()
    algorithms = ("ordinal_logistic", "ogboost", "catboost") if args.algorithm == "all" else (args.algorithm,)
    report = run(args.input, args.output, algorithms)
    print(f"Saved {len(report['experiments'])} binary experiments to {args.output}")
