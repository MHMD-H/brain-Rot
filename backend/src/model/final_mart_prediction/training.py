"""One youth split, training-only search, and four frozen evaluations."""

import json
import math
import platform
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import scipy
import sklearn
from catboost import CatBoostClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import GridSearchCV, RandomizedSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline

if __package__:
    from .config import BASELINE, INTEGRATED, KEY, TARGET, MODEL_TARGET, TARGET_MAP, CLASS_NAMES, SEED, FOLDS, TEST_FRACTION, YOUTH_NOMINAL
    from .data import FinalMartData
    from .evaluation import evaluate, paired_bootstrap
    from .ordinal import OrdinalLogistic
    from .preprocessing import make_preprocessor, numeric_distribution
else:
    from config import BASELINE, INTEGRATED, KEY, TARGET, MODEL_TARGET, TARGET_MAP, CLASS_NAMES, SEED, FOLDS, TEST_FRACTION, YOUTH_NOMINAL
    from data import FinalMartData
    from evaluation import evaluate, paired_bootstrap
    from ordinal import OrdinalLogistic
    from preprocessing import make_preprocessor, numeric_distribution


def split_youth(eligible):
    if eligible[KEY].duplicated().any():
        raise ValueError("Split requires one row per youth")
    train, test = train_test_split(eligible, test_size=TEST_FRACTION, random_state=SEED,
                                   stratify=eligible[MODEL_TARGET])
    if set(train[KEY]) & set(test[KEY]):
        raise AssertionError("Youth crossed train/test boundary")
    return train.copy(), test.copy()


def run(path, output, audit_only=False, algorithms=("ordinal_logistic", "catboost"), negative_weights=None,
        neutral_weights=None,
        cohort="fully_matched", selection_metric="macro_f1"):
    if not algorithms or set(algorithms) - {"ordinal_logistic", "catboost", "random_forest"}:
        raise ValueError("Choose ordinal_logistic, catboost, random_forest, or a combination")
    if cohort not in {"fully_matched", "all_youth"}:
        raise ValueError("Choose fully_matched or all_youth cohort")
    if selection_metric not in {"macro_f1", "accuracy"}:
        raise ValueError("Choose macro_f1 or accuracy as the selection metric")
    for name, weights in (("neutral", neutral_weights), ("negative", negative_weights)):
        if weights is not None and (not weights or any(not math.isfinite(w) or w < 1 for w in weights)):
            raise ValueError(f"{name.capitalize()} class weights must be finite and at least 1")
    if neutral_weights is not None and "catboost" not in algorithms:
        raise ValueError("Neutral class weights require CatBoost")
    data = FinalMartData(path)
    source = data.load()
    report = {"source": "main-db.gold.v_five_source_final_mart export",
              "source_reconciled_to_live_gold": False,
              "analytical_assumption": (
                  "Each FL579 youth is represented once. Independent source-group summaries are used where available "
                  "and imputed where missing; there is no verified common person ID."
                  if cohort == "all_youth" else
                  "Each FL579 youth and matched independent source-group summaries form one course analytical record; "
                  "there is no verified common person ID."),
              "q7_order": {"1": "very positive", "2": "rather positive", "3": "neutral",
                           "4": "rather negative", "5": "very negative"},
              "negative_weight_candidates": negative_weights,
              "neutral_weight_candidates": neutral_weights,
              "cohort": cohort,
              "input_audit": data.audit(source)}
    selected, stages = data.select_cohort(source, fully_matched=cohort == "fully_matched")
    youth, aggregation = data.aggregate_youth(selected)
    eligible, eligibility = data.select_features(youth)
    eligible[MODEL_TARGET] = eligible[TARGET].map(TARGET_MAP).astype(int)
    report.update({"filter_stages": stages, "aggregation": aggregation, "eligibility": eligibility,
                   "model_target": {"column": MODEL_TARGET, "original_q7_to_class": TARGET_MAP,
                                    "class_names": CLASS_NAMES,
                                    "class_support": eligible[MODEL_TARGET].value_counts().sort_index().to_dict()},
                   "feature_meaning": {
                       "youth_social_media_hours": "FL579 youth Q3b typical school-day hours",
                       "country": "FL579 country, nominal", "gender_group": "FL579 gender group, nominal",
                       "parent_avg_total_screen_hours": "matched parent group's estimate of child's total screen hours; not social-media hours",
                       "ukhls_avg_loneliness_score": "matched UKHLS age/gender group's loneliness mean",
                       "ukhls_avg_ghq_caseness_score": "matched UKHLS age/gender group's GHQ caseness mean",
                       "mendeley_avg_crt_score": "equal mean of distinct matched CRT-tier group means; CRT 0–3",
                       "mendeley_avg_rspan_score": "equal mean of distinct matched CRT-tier group means; RSPAN 0–1",
                       "interruption_avg_post_rt_seconds": "equal mean of distinct matched CRT-tier and task-group post-interruption RT means, seconds",
                       "interruption_avg_accuracy_delta": "equal mean of distinct matched CRT-tier and task-group post-minus-pre accuracy proportions"},
                   "excluded_feature_groups": "IDs, Q7, source counts, match flags, outcome-like parent perceived-impact mean, CRT tier and task labels (ambiguous after averaging), age when constant, and youth hours band derived from hours.",
                   "limitations": ["Prediction of self-reported perception, not causal or clinical inference.",
                                   "Group summaries are measurements of independent respondents, not the FL579 youth.",
                                   "In the all-youth cohort, unmatched source summaries are missing and imputed from training data.",
                                   "Match rules use youth age, country, gender and hours, so added group summaries can encode those baseline attributes; a gain cannot establish an independent source effect.",
                                   "Gold Q7 ordinal NULL merges missing, don't-know, and inapplicable source answers; their separate counts cannot be recovered from this 30-column export.",
                                   "CSV has not been reconciled against live Gold in this run."]})
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    if audit_only:
        audit_out = out / "audit"
        audit_out.mkdir(parents=True, exist_ok=True)
        _save_report(audit_out, report)
        return report

    train, test = split_youth(eligible)
    y_train = train[MODEL_TARGET].to_numpy()
    y_test = test[MODEL_TARGET].to_numpy()
    smallest = int(pd.Series(y_train).value_counts().min())
    if smallest < FOLDS:
        raise ValueError(f"Training class support {smallest} is below {FOLDS} CV folds")
    split = {"seed": SEED, "test_fraction": TEST_FRACTION, "train_youth": train[KEY].astype(str).tolist(),
             "test_youth": test[KEY].astype(str).tolist()}
    (out / "split_ids.local.json").write_text(json.dumps(split, indent=2), encoding="utf-8")
    report["split"] = {"seed": SEED, "test_fraction": TEST_FRACTION,
                       "train_youth": len(train), "test_youth": len(test),
                       "train_class_support": pd.Series(y_train).value_counts().sort_index().to_dict(),
                       "test_class_support": pd.Series(y_test).value_counts().sort_index().to_dict()}
    majority_class = int(pd.Series(y_train).mode().iloc[0])
    majority_predictions = np.full(len(y_test), majority_class)
    report["majority_baseline"] = {"predicted_class": CLASS_NAMES[majority_class],
                                   "accuracy": float(np.mean(majority_predictions == y_test)),
                                   "macro_f1": float(f1_score(
                                       y_test, majority_predictions, labels=[1, 2, 3], average="macro", zero_division=0))}
    report["versions"] = {"python": platform.python_version(), "pandas": pd.__version__,
                          "scikit_learn": sklearn.__version__, "scipy": scipy.__version__,
                          "catboost": __import__("catboost").__version__}
    report["cv"] = {"folds": FOLDS, "stratified": True, "shuffle": True, "seed": SEED,
                    "scoring": "accuracy" if selection_metric == "accuracy" else "f1_macro"}
    cv = StratifiedKFold(n_splits=FOLDS, shuffle=True, random_state=SEED)
    predictions = {}
    report["experiments"] = {}
    for algorithm in algorithms:
        for feature_set, columns in (("baseline", BASELINE), ("integrated", INTEGRATED)):
            numeric = [c for c in columns if c not in YOUTH_NOMINAL]
            distribution = numeric_distribution(train, numeric)
            preprocessor = make_preprocessor(distribution, scale=algorithm == "ordinal_logistic")
            if algorithm == "ordinal_logistic":
                classifier = OrdinalLogistic()
                grid = {"model__C": [0.01, 0.1, 1.0, 10.0] if selection_metric == "accuracy" else [0.1, 1.0]}
            elif algorithm == "catboost":
                classifier = CatBoostClassifier(loss_function="MultiClass", verbose=False,
                                                random_seed=SEED, thread_count=2, allow_writing_files=False)
                if selection_metric == "accuracy":
                    grid = {"model__depth": [4, 6, 8], "model__iterations": [150, 300, 500],
                            "model__learning_rate": [0.03, 0.05, 0.1],
                            "model__l2_leaf_reg": [3, 10]}
                else:
                    grid = {"model__depth": [4, 6], "model__iterations": [150],
                            "model__learning_rate": [0.05]}
                if negative_weights is not None or neutral_weights is not None:
                    grid["model__class_weights"] = [
                        [1.0, neutral, negative]
                        for neutral in (neutral_weights or [1.0])
                        for negative in (negative_weights or [1.0])
                    ]
            else:
                classifier = RandomForestClassifier(n_estimators=220, random_state=SEED, n_jobs=-1)
                grid = {"model__max_depth": [8, 16, None],
                        "model__min_samples_leaf": [5, 15, 30],
                        "model__max_features": ["sqrt", 0.5],
                        "model__min_samples_split": [2, 10]}
            pipeline = Pipeline([("preprocess", preprocessor), ("model", classifier)])
            scoring = "accuracy" if selection_metric == "accuracy" else "f1_macro"
            if selection_metric == "accuracy" and algorithm in {"catboost", "random_forest"}:
                search = RandomizedSearchCV(pipeline, grid,
                                            n_iter=16 if algorithm == "catboost" else 10,
                                            random_state=SEED,
                                            cv=cv, scoring=scoring, refit=True,
                                            n_jobs=1, error_score="raise")
            else:
                search = GridSearchCV(pipeline, grid, cv=cv, scoring=scoring, refit=True,
                                      n_jobs=1, error_score="raise")
            search.fit(train[list(columns)], y_train)
            frozen = search.best_estimator_
            name = f"{algorithm}_{feature_set}"
            predictions[name] = np.asarray(frozen.predict(test[list(columns)])).reshape(-1).astype(int)
            metrics = evaluate(frozen, test[list(columns)], y_test)
            report["experiments"][name] = {"features": columns, "numeric_training_audit": distribution,
                                            "candidate_grid": grid, "selected_parameters": search.best_params_,
                                            f"best_cv_{selection_metric}": float(search.best_score_),
                                            "test": metrics}
            joblib.dump(frozen, out / f"{name}.local.joblib")
    report["within_algorithm_comparison"] = {
        algorithm: paired_bootstrap(y_test, predictions[f"{algorithm}_baseline"],
                                    predictions[f"{algorithm}_integrated"], SEED)
        for algorithm in algorithms}
    report["best_by_train_cv"] = max(
        report["experiments"],
        key=lambda name: report["experiments"][name][f"best_cv_{selection_metric}"])
    _save_report(out, report)
    return report


def _save_report(out, report):
    (out / "run_audit.local.json").write_text(json.dumps(report, indent=2, default=int), encoding="utf-8")
    if "experiments" not in report:
        return
    scoring = report["cv"]["scoring"]
    score_key = "best_cv_accuracy" if scoring == "accuracy" else "best_cv_macro_f1"
    selected = report.get("best_by_train_cv") or max(
        report["experiments"], key=lambda name: report["experiments"][name][score_key])
    metrics = report["experiments"][selected]["test"]
    summary = {"model": selected, "accuracy_pct": round(metrics["accuracy"] * 100, 2),
               "positive_recall_pct": round(metrics["per_class"]["1"]["recall"] * 100, 2)}
    (out / "report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    lines = ["# Model results", "", "| Model | Accuracy | Positive recall |",
             "| --- | ---: | ---: |",
             f"| {selected} | {summary['accuracy_pct']:.2f}% | {summary['positive_recall_pct']:.2f}% |", "",
             "Positive recall measures the positive class; accuracy covers all classes."]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Train ordinal and CatBoost comparisons")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--cohort", choices=["fully_matched", "all_youth"], default="fully_matched")
    parser.add_argument("--algorithm", choices=["all", "ordinal_logistic", "catboost", "random_forest"], default="all")
    parser.add_argument("--selection-metric", choices=["macro_f1", "accuracy"], default="macro_f1")
    parser.add_argument("--neutral-weights", help="Comma-separated CatBoost weights for the neutral class, selected by training CV")
    parser.add_argument("--negative-weights", help="Comma-separated CatBoost weights for the negative class, selected by training CV")
    args = parser.parse_args()
    selected = ("ordinal_logistic", "catboost") if args.algorithm == "all" else (args.algorithm,)
    weights = [float(item.strip()) for item in args.negative_weights.split(",")] if args.negative_weights else None
    neutral_weights = [float(item.strip()) for item in args.neutral_weights.split(",")] if args.neutral_weights else None
    output = args.output or Path(__file__).resolve().parent / ("output_three_class_all_youth" if args.cohort == "all_youth" else "output_three_class")
    report = run(args.input, output, algorithms=selected, negative_weights=weights,
                 neutral_weights=neutral_weights, cohort=args.cohort,
                 selection_metric=args.selection_metric)
    print(f"Trained {len(report['experiments'])} experiments. Report: {output / 'report.md'}")
