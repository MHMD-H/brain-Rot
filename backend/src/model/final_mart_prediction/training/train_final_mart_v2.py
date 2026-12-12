"""Three all-youth V2 experiments: scenarios, means, and one original scenario."""
import argparse
import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))
from config import KEY
from preprocessing.schema import DEFAULT_INPUT
from preprocessing.validation import load_v2
from preprocessing.cohort import binary_cohort, EXPERIMENTS
from preprocessing.aggregation import experiment_frames
from preprocessing.splitting import make_assignments, apply_assignments
from preprocessing.feature_sets import FEATURE_SETS
from preprocessing.pipeline import prepare_features
from preprocessing.exports import export_frames
from preprocessing.selection import POLICY
from testing_evaluation.v2_evaluation import youth_predictions, metrics, write_report
from training.estimators import make_estimator, GRIDS, encoded_target


def fit_pipeline(train, features, algorithm, params, gpu):
    pipe = Pipeline([("preprocess", prepare_features(train, features, algorithm)),
                     ("model", make_estimator(algorithm, params, gpu))])
    pipe.fit(train[list(features)], encoded_target(train, algorithm))
    return pipe


def select_parameters(train, features, algorithm, gpu):
    candidates = []
    for params in GRIDS[algorithm]:
        started = time.perf_counter()
        fold_metrics = []
        for fold in range(3):
            fit = train.loc[train.cv_fold.ne(fold)]
            validation = train.loc[train.cv_fold.eq(fold)]
            if set(fit[KEY]) & set(validation[KEY]):
                raise AssertionError("Youth leaked across CV")
            pipe = fit_pipeline(fit, features, algorithm, params, gpu)
            pred = youth_predictions(validation, pipe.predict_proba(validation[list(features)]))
            fold_metrics.append(metrics(pred))
        candidates.append({"parameters": params,
                           "accuracy": float(np.mean([m["accuracy"] for m in fold_metrics])),
                           "macro_f1": float(np.mean([m["macro_f1"] for m in fold_metrics])),
                           "fold_metrics": fold_metrics})
        print(f"  CV {algorithm} {params}: accuracy={candidates[-1]['accuracy']:.4f}, seconds={time.perf_counter() - started:.1f}", flush=True)
    return max(candidates, key=lambda m: (m["accuracy"], m["macro_f1"])), candidates


def run(path=DEFAULT_INPUT, output=None, algorithms=("ordinal_logistic", "xgboost", "catboost"),
        cohorts=EXPERIMENTS, feature_sets=tuple(FEATURE_SETS), gpu=True, resume=False,
        catboost_cpu=False):
    output = Path(output) if output else PACKAGE_ROOT / "testing_evaluation/v2_run"
    output.mkdir(parents=True, exist_ok=True)
    models = output / "models"; models.mkdir(exist_ok=True)
    _, source, source_audit = load_v2(path)
    binary = binary_cohort(source)
    assignments = make_assignments(binary)
    assignments.to_csv(output / "split_assignments.local.csv", index=False)
    frames = experiment_frames(binary)
    export_frames(frames, assignments, output)
    audit = {"input_path": str(path), "input_sha256": source_audit["input_sha256"],
             "source_audit": source_audit, "seed": 42, "cv_folds": 3,
             "gpu_requested": gpu, "catboost_cpu": catboost_cpu, "cohorts": {}, "results": {},
             "feature_sets": {k: list(v) for k, v in FEATURE_SETS.items()},
             "experiment_design": list(EXPERIMENTS), "single_scenario_selection": POLICY,
             "all_null_training_numeric_policy": "median imputer keep_empty_features => zero",
             "cv_selection": "youth accuracy, macro F1 tie-break"}
    audit_path = output / "run_audit.json"
    if resume and audit_path.exists():
        previous = json.loads(audit_path.read_text(encoding="utf-8"))
        if previous["input_sha256"] != audit["input_sha256"] or previous["feature_sets"] != audit["feature_sets"] or previous["gpu_requested"] != gpu:
            raise ValueError("Resume configuration differs from existing run")
        if previous.get("catboost_cpu", False) != catboost_cpu and any(
            r["algorithm"] == "catboost" for r in previous["results"].values()
        ):
            raise ValueError("Cannot change CatBoost backend after completed CatBoost comparisons")
        audit["results"] = {k: r for k, r in previous["results"].items() if r["cohort"] in EXPERIMENTS}
    for name in cohorts:
        data = apply_assignments(frames[name], assignments)
        train = data.loc[data.split.eq("train")].copy()
        test = data.loc[data.split.eq("test")].copy()
        if set(train[KEY]) & set(test[KEY]):
            raise AssertionError("Youth leaked across outer split")
        audit["cohorts"][name] = {"train_rows": len(train), "test_rows": len(test),
                                   "train_youth": train[KEY].nunique(), "test_youth": test[KEY].nunique(),
                                   "positive_youth": int(data.drop_duplicates(KEY)._binary_target.eq(1).sum()),
                                   "negative_youth": int(data.drop_duplicates(KEY)._binary_target.eq(2).sum())}
        for algorithm in algorithms:
            algorithm_gpu = gpu and not (algorithm == "catboost" and catboost_cpu)
            for set_name in feature_sets:
                features = FEATURE_SETS[set_name]
                run_id = f"{name}__{algorithm}__{set_name}"
                if resume and run_id in audit["results"]:
                    print(f"RESUME {run_id}", flush=True)
                    continue
                print(f"TRAIN {run_id} ({len(train)} rows / {train[KEY].nunique()} youths)", flush=True)
                selected, candidates = select_parameters(train, features, algorithm, algorithm_gpu)
                pipe = fit_pipeline(train, features, algorithm, selected["parameters"], algorithm_gpu)
                # Final test is evaluated only after CV selection for this candidate.
                predictions = youth_predictions(test, pipe.predict_proba(test[list(features)]))
                predictions.to_csv(output / f"{run_id}.predictions.local.csv", index=False)
                scores = metrics(predictions)
                model = pipe.named_steps["model"]
                record = {"cohort": name, "algorithm": algorithm, "feature_set": set_name,
                          "features": list(features), "selected_parameters": selected["parameters"],
                          "cv_accuracy": selected["accuracy"], "cv_macro_f1": selected["macro_f1"],
                          "cv_candidates": candidates, "test": scores,
                          "requested_backend": "GPU" if algorithm_gpu and algorithm != "ordinal_logistic" else "CPU",
                          "ordinal_converged": bool(model.converged_) if hasattr(model, "converged_") else None}
                audit["results"][run_id] = record
                joblib.dump(pipe, models / f"{run_id}.joblib")
                audit_path.write_text(json.dumps(audit, indent=2), encoding="utf-8")
                write_report(audit, output)
                print(f"DONE {run_id}: CV={selected['accuracy']:.4f}, test={scores['accuracy']:.4f}, F1={scores['macro_f1']:.4f}", flush=True)
    rows = [{"experiment": k, "cohort": v["cohort"], "algorithm": v["algorithm"],
             "feature_set": v["feature_set"], "cv_accuracy": v["cv_accuracy"],
             "accuracy": v["test"]["accuracy"], "macro_f1": v["test"]["macro_f1"],
             "roc_auc": v["test"]["roc_auc_negative"],
             "negative_recall": v["test"]["class_recall"]["negative"]}
            for k, v in audit["results"].items()]
    pd.DataFrame(rows).to_csv(output / "comparison.csv", index=False)
    write_report(audit, output)
    return audit


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--algorithms", nargs="+", choices=tuple(GRIDS), default=list(GRIDS))
    parser.add_argument("--cohorts", nargs="+", choices=EXPERIMENTS, default=list(EXPERIMENTS))
    parser.add_argument("--feature-sets", nargs="+", choices=tuple(FEATURE_SETS), default=list(FEATURE_SETS))
    parser.add_argument("--cpu", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--catboost-cpu", action="store_true", help="Use CPU for CatBoost while retaining GPU for XGBoost")
    args = parser.parse_args()
    result = run(args.input, args.output, args.algorithms, args.cohorts, args.feature_sets,
                 gpu=not args.cpu, resume=args.resume, catboost_cpu=args.catboost_cpu)
    print(f"Completed {len(result['results'])} model comparisons", flush=True)
