"""Fair, youth-disjoint comparison for original or grouped Q7 labels."""

import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, mean_absolute_error
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from data import FinalMartData
from ordinal import OrdinalLogistic
from preprocessing import make_preprocessor, numeric_distribution
from config import FLAGS, KEY, TARGET
from priority1.config import (CLASSES, CLASS_NAMES, FEATURE_SETS, THREE_CLASS_MAP,
                              THREE_CLASS_NAMES, INTEGRATED_PRIORITY1, MART_COLUMNS, NEW_FIELDS)

SEED = 42


def prepare(path, cohort="fully_matched", mart_columns=MART_COLUMNS, feature_columns=INTEGRATED_PRIORITY1):
    data = FinalMartData(path, columns=mart_columns, feature_columns=feature_columns)
    source = data.load()
    selected, stages = data.select_cohort(source, fully_matched=cohort == "fully_matched")
    youth, aggregation = data.aggregate_youth(selected)
    eligible, eligibility = data.select_features(youth)
    return data, source, eligible, {"filter_stages": stages, "aggregation": aggregation,
                                   "eligibility": eligibility}


def evaluate(model, x, y, classes, label_shift=0):
    prediction = np.asarray(model.predict(x)).reshape(-1).astype(int) + label_shift
    return prediction, {"accuracy": float(accuracy_score(y, prediction)),
                        "macro_f1": float(f1_score(y, prediction, labels=classes, average="macro", zero_division=0)),
                        "ordinal_mae": float(mean_absolute_error(y, prediction)),
                        "class_support": {str(c): int(np.sum(y == c)) for c in classes},
                        "per_class": {str(c): {"recall": float(np.sum((y == c) & (prediction == c)) / max(1, np.sum(y == c))),
                                                "f1": float(f1_score(y == c, prediction == c, zero_division=0))}
                                      for c in classes},
                        "confusion_matrix": confusion_matrix(y, prediction, labels=classes).tolist()}


def bootstrap_difference(y, a, b, classes, repeats=1000):
    rng = np.random.default_rng(SEED)
    differences = []
    for _ in range(repeats):
        idx = rng.integers(0, len(y), len(y))
        differences.append(f1_score(y[idx], b[idx], labels=classes, average="macro", zero_division=0)
                           - f1_score(y[idx], a[idx], labels=classes, average="macro", zero_division=0))
    return {"macro_f1_delta": float(f1_score(y, b, labels=classes, average="macro", zero_division=0)
                                    - f1_score(y, a, labels=classes, average="macro", zero_division=0)),
            "paired_bootstrap_95pct": [float(x) for x in np.quantile(differences, [0.025, 0.975])]}


def run(path, output, cohort="fully_matched", algorithms=("ordinal_logistic", "ogboost", "catboost"),
        labels="five", feature_sets=FEATURE_SETS, mart_columns=MART_COLUMNS,
        nominal_fields=NEW_FIELDS, comparison_pairs=None, experiment_name="priority 1"):
    if cohort not in {"fully_matched", "all_youth"}:
        raise ValueError("Unknown cohort")
    if labels not in {"five", "three"}:
        raise ValueError("Choose five or three labels")
    classes = CLASSES if labels == "five" else tuple(THREE_CLASS_NAMES)
    class_names = CLASS_NAMES if labels == "five" else THREE_CLASS_NAMES
    if "ogboost" in algorithms:
        try:
            import ogboost
        except ImportError as exc:
            raise RuntimeError("Install ogboost to run all three models: python -m pip install ogboost==0.8.4") from exc
    output = Path(output)
    data, source, eligible, audit = prepare(path, cohort, mart_columns,
                                             tuple(dict.fromkeys(c for cols in feature_sets.values() for c in cols)))
    train, test = train_test_split(eligible, test_size=0.2, random_state=SEED,
                                   stratify=eligible[TARGET])
    if set(train[KEY]) & set(test[KEY]):
        raise AssertionError("Youth crossed split boundary")
    if train[TARGET].value_counts().min() < 3:
        raise ValueError("A Q7 class has fewer than three training rows")
    output.mkdir(parents=True, exist_ok=True)
    report = {"input_sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
              "input_file": Path(path).name, "source_reconciled_to_live_gold": False,
              "cohort": cohort, "source_rows": len(source), "eligible_youth": len(eligible),
              "train_youth": len(train), "test_youth": len(test), "class_names": class_names,
              "target": "original FL579 youth Q7 codes 1-5" if labels == "five" else
                        "Q7: 1/2 positive, 3 neutral, 4/5 negative",
              "original_q7_to_label": {int(k): int(k if labels == "five" else v)
                                       for k, v in THREE_CLASS_MAP.items()},
              "audit": audit, "experiments": {}, "comparisons": {},
              "limitations": ["Independent parent, UKHLS, Mendeley and interruption group averages are not youth-level observations.",
                              "Matching groups on youth attributes can encode the baseline features.",
                              "Q4_2 and Q6a are contemporaneous self-reports; neither establishes causation."]}
    # Split on the original five codes first: the same youth IDs are used by
    # the five- and three-class experiments on the same export.
    y_train = train[TARGET].map(THREE_CLASS_MAP).to_numpy(dtype=int) if labels == "three" else train[TARGET].to_numpy(dtype=int)
    y_test = test[TARGET].map(THREE_CLASS_MAP).to_numpy(dtype=int) if labels == "three" else test[TARGET].to_numpy(dtype=int)
    report["train_class_support"] = {str(c): int(np.sum(y_train == c)) for c in classes}
    report["test_class_support"] = {str(c): int(np.sum(y_test == c)) for c in classes}
    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=SEED)
    predictions = {}
    for algorithm in algorithms:
        for feature_set, columns in feature_sets.items():
            survey_columns = tuple(c for c in nominal_fields if c in columns)
            numeric = [c for c in columns if c not in (*survey_columns, "country", "gender_group")]
            distribution = numeric_distribution(train, numeric)
            # Keep the imputation policy fixed before CV; statistics are fitted in each fold.
            for info in distribution.values():
                info["imputation"] = "median"
            prep = make_preprocessor(distribution, scale=algorithm == "ordinal_logistic",
                                     nominal_questions=survey_columns,
                                     spline_columns=("youth_social_media_hours",) if algorithm == "ordinal_logistic" else ())
            label_shift = 0
            if algorithm == "ordinal_logistic":
                model = OrdinalLogistic(n_classes=len(classes), max_iter=500)
                grid = {"model__C": [0.1, 1.0]}
            elif algorithm == "ogboost":
                from ogboost import GradientBoostingOrdinal
                model = GradientBoostingOrdinal(n_estimators=100, learning_rate=0.05,
                                                random_state=SEED)
                grid = {"model__n_estimators": [100, 200]}
                label_shift = 1  # OGBoost requires zero-based labels.
            elif algorithm == "catboost":
                model = CatBoostClassifier(loss_function="MultiClass", verbose=False, random_seed=SEED,
                                           thread_count=2, allow_writing_files=False)
                grid = {"model__depth": [4, 6], "model__iterations": [150],
                        "model__learning_rate": [0.05]}
            else:
                raise ValueError(f"Unknown algorithm: {algorithm}")
            fitted = GridSearchCV(Pipeline([("preprocess", prep), ("model", model)]), grid,
                                  cv=cv, scoring="f1_macro", n_jobs=1, refit=True, error_score="raise")
            fitted.fit(train[list(columns)], y_train - label_shift)
            prediction, metrics = evaluate(fitted.best_estimator_, test[list(columns)], y_test, classes, label_shift)
            name = f"{algorithm}_{feature_set}"
            predictions[name] = prediction
            report["experiments"][name] = {"features": list(columns),
                                            "numeric_train_audit": distribution,
                                            "cv_macro_f1": float(fitted.best_score_),
                                            "model_converged": getattr(fitted.best_estimator_.named_steps["model"], "converged_", None),
                                            "selected_parameters": fitted.best_params_, "test": metrics}
            joblib.dump(fitted.best_estimator_, output / f"{name}.local.joblib")
        pairs = comparison_pairs if comparison_pairs is not None else (
            ("baseline", "priority1", "priority1_minus_baseline"),
            ("priority1", "priority1_integrated", "integrated_minus_priority1"))
        report["comparisons"][algorithm] = {
            key: bootstrap_difference(y_test, predictions[f"{algorithm}_{before}"],
                                      predictions[f"{algorithm}_{after}"], classes)
            for before, after, key in pairs}
    report["versions"] = {"python": platform.python_version(), "pandas": pd.__version__,
                           "ogboost": __import__("ogboost").__version__ if "ogboost" in algorithms and hasattr(__import__("ogboost"), "__version__") else None,
                           "catboost": __import__("catboost").__version__}
    (output / "run_audit.local.json").write_text(json.dumps(report, indent=2, default=int), encoding="utf-8")
    (output / "split_ids.local.json").write_text(json.dumps({"train": train[KEY].astype(str).tolist(),
                                                               "test": test[KEY].astype(str).tolist()}, indent=2), encoding="utf-8")
    lines = [f"# Q7 {labels}-class, {experiment_name} comparison", "",
             f"Input: `{Path(path).name}` (SHA-256 `{report['input_sha256']}`); live SQL reconciliation: pending.", "",
             f"Cohort: {cohort}; {len(train)} train and {len(test)} test distinct youths.", "",
             "| Experiment | CV macro F1 | Test macro F1 | Test ordinal MAE | Test accuracy |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for name, result in report["experiments"].items():
        metric = result["test"]
        lines.append(f"| {name} | {result['cv_macro_f1']:.3f} | {metric['macro_f1']:.3f} | {metric['ordinal_mae']:.3f} | {metric['accuracy']:.3f} |")
    lines.extend(["", "Matched source summaries refer to independent groups, not the individual FL579 youth."])
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--labels", choices=["five", "three"], default="five")
    parser.add_argument("--cohort", choices=["fully_matched", "all_youth"], default="fully_matched")
    parser.add_argument("--algorithm", choices=["all", "ordinal_logistic", "ogboost", "catboost"], default="all")
    args = parser.parse_args()
    algorithms = ("ordinal_logistic", "ogboost", "catboost") if args.algorithm == "all" else (args.algorithm,)
    output = args.output or ROOT / f"output_priority1_{args.labels}_class"
    result = run(args.input, output, args.cohort, algorithms, args.labels)
    print(f"Saved {len(result['experiments'])} experiments to {output}")
