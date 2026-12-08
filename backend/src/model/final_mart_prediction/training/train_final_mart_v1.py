"""GPU-tuned repeated-row binary Q7 experiment on final-mart-V1.

Each youth is assigned wholly to one outer split and one CV fold. CV selects
hyperparameters by youth-level accuracy after averaging that youth's scenario
probabilities. Neutral and unresolved Q7 responses remain excluded as before.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from sklearn.base import clone
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PACKAGE_ROOT.parents[3]
for candidate in (str(PACKAGE_ROOT), str(REPO_ROOT)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from config import KEY, TARGET  # noqa: E402
from ordinal import OrdinalLogistic  # noqa: E402
from preprocessing import make_preprocessor, numeric_distribution  # noqa: E402
from preprocessing.feature_contract import BASELINE, NEW_FIELDS, PRIORITY2_INTEGRATED, SECOND_FIELDS  # noqa: E402
from preprocessing.final_mart_v1 import DEFAULT_INPUT, load_final_mart  # noqa: E402
from testing_evaluation.metrics import aggregate_predictions, score  # noqa: E402

BINARY_MAP = {1: 1, 2: 1, 4: 2, 5: 2}  # original Q7 -> positive / negative
SEED = 42
FEATURE_SETS = {"baseline": BASELINE, "priority2_integrated": PRIORITY2_INTEGRATED}


def make_estimator(algorithm, parameters, use_gpu=True):
    if algorithm == "ordinal_logistic":
        return OrdinalLogistic(n_classes=2, max_iter=500, **parameters)
    if algorithm == "catboost":
        return CatBoostClassifier(
            loss_function="Logloss", eval_metric="Accuracy", verbose=False,
            random_seed=SEED, thread_count=4, allow_writing_files=False,
            task_type="GPU" if use_gpu else "CPU", devices="0",
            **parameters,
        )
    if algorithm == "xgboost":
        return XGBClassifier(
            objective="binary:logistic", eval_metric="logloss", random_state=SEED,
            n_jobs=4, tree_method="hist", device="cuda" if use_gpu else "cpu",
            **parameters,
        )
    raise ValueError(f"Unsupported algorithm: {algorithm}")


GRIDS = {
    "ordinal_logistic": [{"C": value} for value in (0.1, 1.0, 10.0)],
    "catboost": [
        {"iterations": 400, "depth": 4, "learning_rate": 0.04, "l2_leaf_reg": 3},
        {"iterations": 600, "depth": 5, "learning_rate": 0.04, "l2_leaf_reg": 5},
        {"iterations": 400, "depth": 6, "learning_rate": 0.06, "l2_leaf_reg": 7},
        {"iterations": 700, "depth": 6, "learning_rate": 0.03, "l2_leaf_reg": 5},
    ],
    "xgboost": [
        {"n_estimators": 300, "max_depth": 2, "learning_rate": 0.04,
         "subsample": 0.9, "colsample_bytree": 0.9, "min_child_weight": 3},
        {"n_estimators": 450, "max_depth": 3, "learning_rate": 0.04,
         "subsample": 0.9, "colsample_bytree": 0.9, "min_child_weight": 3},
        {"n_estimators": 300, "max_depth": 4, "learning_rate": 0.06,
         "subsample": 0.85, "colsample_bytree": 0.9, "min_child_weight": 5},
        {"n_estimators": 500, "max_depth": 3, "learning_rate": 0.025,
         "subsample": 0.85, "colsample_bytree": 0.8, "min_child_weight": 5},
    ],
}


def prepare_features(train, features, algorithm):
    nominal_answers = [c for c in (*NEW_FIELDS, *SECOND_FIELDS) if c in features]
    categorical = {"country", "gender_group", *nominal_answers}
    numeric = [c for c in features if c not in categorical]
    distribution = numeric_distribution(train, numeric)
    for info in distribution.values():
        info["imputation"] = "median"
    ordinal = algorithm == "ordinal_logistic"
    return make_preprocessor(distribution, scale=ordinal,
                             nominal_questions=nominal_answers,
                             spline_columns=("youth_social_media_hours",) if ordinal else ())


def encoded_target(frame, algorithm):
    values = frame["_binary_target"].to_numpy(dtype=int)
    return values if algorithm == "ordinal_logistic" else values - 1


def cv_splits(train_rows, key, target, n_splits=3):
    youth = train_rows[[key, target]].drop_duplicates(key).sort_values(key)
    splitter = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=SEED)
    folds = []
    for a, b in splitter.split(youth[key], youth[target]):
        a_ids = set(youth.iloc[a][key].astype(str))
        b_ids = set(youth.iloc[b][key].astype(str))
        if a_ids & b_ids:
            raise AssertionError("A youth leaked across CV folds")
        folds.append((a_ids, b_ids))
    return folds


def evaluate_cv(train, features, algorithm, use_gpu, selection_metric="accuracy"):
    folds = cv_splits(train, KEY, "_binary_target")
    records = []
    for params in GRIDS[algorithm]:
        fold_scores = []
        for train_ids, val_ids in folds:
            fold_train = train.loc[train[KEY].isin(train_ids)]
            fold_val = train.loc[train[KEY].isin(val_ids)]
            prep = prepare_features(fold_train, features, algorithm)
            pipe = Pipeline([("preprocess", clone(prep)),
                             ("model", make_estimator(algorithm, params, use_gpu))])
            pipe.fit(fold_train[list(features)], encoded_target(fold_train, algorithm))
            _, actual, predicted = aggregate_predictions(
                fold_val, pipe.predict_proba(fold_val[list(features)]),
                KEY, "_binary_target", {1: 1, 2: 2})
            fold_scores.append(score(actual, predicted))
        records.append({
            "parameters": params,
            "fold_youth_accuracy": [r["accuracy"] for r in fold_scores],
            "fold_youth_balanced_accuracy": [r["balanced_accuracy"] for r in fold_scores],
            "mean_youth_accuracy": float(np.mean([r["accuracy"] for r in fold_scores])),
            "mean_youth_balanced_accuracy": float(np.mean([r["balanced_accuracy"] for r in fold_scores])),
            "mean_youth_macro_f1": float(np.mean([r["macro_f1"] for r in fold_scores])),
        })
    return max(records, key=lambda item: (item[f"mean_youth_{selection_metric}"],
                                          item["mean_youth_macro_f1"])), records


def run(input_path=DEFAULT_INPUT, output_dir=None, algorithms=("ordinal_logistic", "xgboost", "catboost"),
        use_gpu=True, selection_metric="accuracy", models_dir=None):
    if selection_metric != "accuracy":
        raise ValueError("The final V1 run selects by accuracy")
    input_path = Path(input_path)
    output_dir = Path(output_dir) if output_dir else PACKAGE_ROOT / "testing_evaluation" / "final_run"
    output_dir.mkdir(parents=True, exist_ok=True)
    models_dir = Path(models_dir) if models_dir else PACKAGE_ROOT / "training" / "final_models"
    models_dir.mkdir(parents=True, exist_ok=True)

    loader, source, source_audit = load_final_mart(input_path)
    fully_matched, stages = loader.select_cohort(source)
    neutral_rows = int(fully_matched[TARGET].eq(3).sum())
    unresolved_rows = int((~fully_matched[TARGET].isin((*BINARY_MAP, 3))).sum())
    matched = fully_matched.loc[fully_matched[TARGET].isin(BINARY_MAP)].copy()
    matched[KEY] = matched[KEY].astype(str)
    if matched.groupby(KEY)[TARGET].nunique(dropna=False).gt(1).any():
        raise ValueError("A youth has inconsistent Q7 responses across scenario rows")
    matched["_binary_target"] = matched[TARGET].map(BINARY_MAP).astype(int)
    youth = matched[[KEY, "_binary_target"]].drop_duplicates(KEY).sort_values(KEY)
    train_youth, test_youth = train_test_split(
        youth, test_size=0.2, random_state=SEED, stratify=youth["_binary_target"])
    train_ids, test_ids = set(train_youth[KEY]), set(test_youth[KEY])
    if train_ids & test_ids:
        raise AssertionError("A youth leaked across the outer split")
    train = matched.loc[matched[KEY].isin(train_ids)].copy()
    test = matched.loc[matched[KEY].isin(test_ids)].copy()
    (output_dir / "split_ids.local.json").write_text(json.dumps({
        "train": sorted(train_ids), "test": sorted(test_ids),
    }, indent=2), encoding="utf-8")

    audit = {
        "input_path": str(input_path),
        "input_sha256": hashlib.sha256(input_path.read_bytes()).hexdigest(),
        "live_sql_reconciled": False,
        "source_audit": source_audit,
        "fully_matched_filter_stages": stages,
        "original_q7_to_binary": BINARY_MAP,
        "class_names": {1: "positive", 2: "negative"},
        "fully_matched_rows_before_q7_filter": int(len(fully_matched)),
        "excluded_neutral_rows": neutral_rows,
        "excluded_missing_or_other_rows": unresolved_rows,
        "eligible_youth": int(youth[KEY].nunique()),
        "eligible_scenario_rows": int(len(matched)),
        "train_youth": int(len(train_ids)), "test_youth": int(len(test_ids)),
        "train_rows": int(len(train)), "test_rows": int(len(test)),
        "cv_folds": 3,
        "rows_per_youth": {str(k): int(v) for k, v in matched.groupby(KEY).size().value_counts().sort_index().items()},
        "gpu_requested": bool(use_gpu), "experiments": {},
        "selection_metric": selection_metric,
        "notes": ["Rows for one youth remain in one split and one CV fold.",
                  "Primary scores count each youth once after averaging scenario probabilities.",
                  "Neutral and unresolved Q7 responses are excluded as in the previous binary run.",
                  "Training uses the existing median-imputation and one-hot encoding policy.",
                  f"Hyperparameter selection uses youth-level CV {selection_metric}; macro F1 breaks ties."],
    }

    for algorithm in algorithms:
        for feature_name, features in FEATURE_SETS.items():
            experiment_name = f"{algorithm}_{feature_name}"
            best, candidates = evaluate_cv(train, features, algorithm, use_gpu, selection_metric)
            prep = prepare_features(train, features, algorithm)
            fitted = Pipeline([("preprocess", clone(prep)),
                               ("model", make_estimator(algorithm, best["parameters"], use_gpu))])
            fitted.fit(train[list(features)], encoded_target(train, algorithm))
            row_probs = fitted.predict_proba(test[list(features)])
            ids, youth_true, youth_pred = aggregate_predictions(
                test, row_probs, KEY, "_binary_target", {1: 1, 2: 2})
            row_true = test["_binary_target"].to_numpy(dtype=int)
            row_pred = np.asarray(fitted.predict(test[list(features)])).astype(int)
            if algorithm != "ordinal_logistic":
                row_pred += 1
            record = {
                "features": list(features), "selected_parameters": best["parameters"],
                "cv_candidates": candidates,
                "cv_selected_mean_accuracy": best["mean_youth_accuracy"],
                "cv_selected_mean_balanced_accuracy": best["mean_youth_balanced_accuracy"],
                "youth_test": score(youth_true, youth_pred),
                "row_test_diagnostic": score(row_true, row_pred),
                "youth_test_ids": len(ids),
                "gpu_used": algorithm != "ordinal_logistic" and bool(use_gpu),
            }
            audit["experiments"][experiment_name] = record
            joblib.dump(fitted, models_dir / f"{experiment_name}.joblib")
            (output_dir / "run_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")

    lines = [f"# Final mart V1: repeated-row binary Q7 ({selection_metric} selection)", "",
             f"Input rows: {len(source):,}; fully matched binary scenario rows: {len(matched):,}; "
             f"eligible youths: {len(youth):,} ({len(train_ids):,} train / {len(test_ids):,} test); "
             f"scenario rows: {len(train):,} train / {len(test):,} test.", "",
             f"CV selects parameters by youth-level {selection_metric} after averaging scenario-row probabilities.",
             "All repeated rows for a youth stay in the same split and fold. The V1 split is regenerated from this export; historical test metrics use a different youth split.", "",
             "| Model | Feature set | CV accuracy | Test accuracy | Macro F1 | Positive recall | Negative recall |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for name, result in audit["experiments"].items():
        metric = result["youth_test"]
        algorithm = next(a for a in ("ordinal_logistic", "xgboost", "catboost") if name.startswith(a + "_"))
        lines.append(f"| {algorithm} | {name[len(algorithm) + 1:]} | "
                     f"{result['cv_selected_mean_accuracy']:.3f} | {metric['accuracy']:.3f} | "
                     f"{metric['macro_f1']:.3f} | {metric['class_recall']['positive']:.3f} | "
                     f"{metric['class_recall']['negative']:.3f} |")
    lines.extend(["", "Confusion matrices count youths; rows are actual positive/negative and columns are predicted positive/negative.", ""])
    for name, result in audit["experiments"].items():
        lines.extend([f"## {name}", "", "```json",
                      json.dumps(result["youth_test"]["confusion_matrix"]), "```", ""])
    (output_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")
    return audit


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--algorithm", choices=("all", "ordinal_logistic", "xgboost", "catboost"), default="all")
    parser.add_argument("--models-output", type=Path, default=None)
    parser.add_argument("--cpu", action="store_true", help="Force CPU if GPU execution is unavailable")
    args = parser.parse_args()
    algos = ("ordinal_logistic", "xgboost", "catboost") if args.algorithm == "all" else (args.algorithm,)
    results = run(args.input, args.output, algos, use_gpu=not args.cpu,
                  selection_metric="accuracy", models_dir=args.models_output)
    default_output = PACKAGE_ROOT / "testing_evaluation" / "final_run"
    print(f"Saved {len(results['experiments'])} experiments to {args.output or default_output}")
