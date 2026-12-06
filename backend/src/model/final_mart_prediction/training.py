"""One youth split, training-only search, and four frozen evaluations."""

import json
import platform
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import scipy
import sklearn
from catboost import CatBoostClassifier
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline

if __package__:
    from .config import BASELINE, INTEGRATED, KEY, TARGET, SEED, FOLDS, TEST_FRACTION, YOUTH_NOMINAL
    from .data import FinalMartData
    from .evaluation import evaluate, paired_bootstrap
    from .ordinal import OrdinalLogistic
    from .preprocessing import make_preprocessor, numeric_distribution
else:
    from config import BASELINE, INTEGRATED, KEY, TARGET, SEED, FOLDS, TEST_FRACTION, YOUTH_NOMINAL
    from data import FinalMartData
    from evaluation import evaluate, paired_bootstrap
    from ordinal import OrdinalLogistic
    from preprocessing import make_preprocessor, numeric_distribution


def split_youth(eligible):
    if eligible[KEY].duplicated().any():
        raise ValueError("Split requires one row per youth")
    train, test = train_test_split(eligible, test_size=TEST_FRACTION, random_state=SEED,
                                   stratify=eligible[TARGET])
    if set(train[KEY]) & set(test[KEY]):
        raise AssertionError("Youth crossed train/test boundary")
    return train.copy(), test.copy()


def run(path, output, audit_only=False, algorithms=("ordinal_logistic", "catboost")):
    if not algorithms or set(algorithms) - {"ordinal_logistic", "catboost"}:
        raise ValueError("Choose ordinal_logistic, catboost, or both")
    data = FinalMartData(path)
    source = data.load()
    report = {"source": "main-db.gold.v_five_source_final_mart export",
              "source_reconciled_to_live_gold": False,
              "analytical_assumption": "Each FL579 youth and matched independent source-group summaries form one course analytical record; there is no verified common person ID.",
              "q7_order": {"1": "very positive", "2": "rather positive", "3": "neutral",
                           "4": "rather negative", "5": "very negative"},
              "input_audit": data.audit(source)}
    matched, stages = data.select_cohort(source)
    youth, aggregation = data.aggregate_youth(matched)
    eligible, eligibility = data.select_features(youth)
    report.update({"filter_stages": stages, "aggregation": aggregation, "eligibility": eligibility,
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
    y_train = train[TARGET].astype(int).to_numpy()
    y_test = test[TARGET].astype(int).to_numpy()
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
    report["versions"] = {"python": platform.python_version(), "pandas": pd.__version__,
                          "scikit_learn": sklearn.__version__, "scipy": scipy.__version__,
                          "catboost": __import__("catboost").__version__}
    report["cv"] = {"folds": FOLDS, "stratified": True, "shuffle": True, "seed": SEED,
                    "scoring": "f1_macro"}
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
                grid = {"model__C": [0.1, 1.0]}
            else:
                classifier = CatBoostClassifier(loss_function="MultiClass", verbose=False,
                                                random_seed=SEED, thread_count=2, allow_writing_files=False)
                grid = {"model__depth": [4, 6], "model__iterations": [150],
                        "model__learning_rate": [0.05]}
            pipeline = Pipeline([("preprocess", preprocessor), ("model", classifier)])
            search = GridSearchCV(pipeline, grid, cv=cv, scoring="f1_macro", refit=True,
                                  n_jobs=1, error_score="raise")
            search.fit(train[list(columns)], y_train)
            frozen = search.best_estimator_
            name = f"{algorithm}_{feature_set}"
            predictions[name] = np.asarray(frozen.predict(test[list(columns)])).reshape(-1).astype(int)
            metrics = evaluate(frozen, test[list(columns)], y_test)
            report["experiments"][name] = {"features": columns, "numeric_training_audit": distribution,
                                            "candidate_grid": grid, "selected_parameters": search.best_params_,
                                            "best_cv_macro_f1": float(search.best_score_),
                                            "test": metrics}
            joblib.dump(frozen, out / f"{name}.local.joblib")
    report["within_algorithm_comparison"] = {
        algorithm: paired_bootstrap(y_test, predictions[f"{algorithm}_baseline"],
                                    predictions[f"{algorithm}_integrated"], SEED)
        for algorithm in algorithms}
    _save_report(out, report)
    return report


def _save_report(out, report):
    (out / "report.json").write_text(json.dumps(report, indent=2, default=int), encoding="utf-8")
    lines = ["# Final mart predictive analysis", "", report["analytical_assumption"], "",
             "Q7 runs from 1 (very positive) to 5 (very negative). Results are predictive associations, not causal or clinical findings.", "",
             f"Source rows: {report['input_audit']['source_rows']}; unique source youths: {report['input_audit']['unique_youth']}; fully matched youths: {report['aggregation']['aggregated_youth']}; valid-Q7 youths: {report['eligibility']['eligible_youth']}.", "",
             "## Filter stages", ""]
    lines += [f"- {s['filter']}: {s['rows']} rows, {s['youth']} youths" for s in report["filter_stages"]]
    lines += ["", "## Q7 exclusions", "", str(report["eligibility"]["q7_excluded"]), ""]
    lines += ["Gold Q7 NULL does not retain the source answer, so missing, don't-know, and inapplicable cannot be separated from this export.", ""]
    if "experiments" not in report:
        lines += ["Numerical model results pending. Run without `--audit-only`."]
    else:
        lines += ["## Frozen test results", ""]
        for name, result in report["experiments"].items():
            metrics = result["test"]
            lines += [f"- {name}: accuracy {metrics['accuracy']:.4f} ({metrics['correct_predictions']}/{metrics['evaluated_youth']}), macro F1 {metrics['macro_f1']:.4f}, ordered MAE {metrics['mae_ordered_codes']:.4f}"]
        lines += ["", "## Integrated minus baseline macro F1", ""]
        for name, result in report["within_algorithm_comparison"].items():
            lines += [f"- {name}: {result['macro_f1_difference']:+.4f}, paired bootstrap 95% interval {result['paired_bootstrap_95pct']}"]
        for name, comparison in report["within_algorithm_comparison"].items():
            direction = "improved" if comparison["macro_f1_difference"] > 0 else "reduced"
            lines += [f"On this fixed test cohort, integrated features {direction} {name} macro F1."]
        if len(report["within_algorithm_comparison"]) == 2:
            lines += ["Improvement is not consistent across algorithms; read the intervals and ordered MAE alongside macro F1."]
        lines += ["", "Full class support, per-class precision/recall/F1 and confusion matrices are in `report.json`."]
    lines += ["", "The exported CSV was not reconciled with live Gold by this run."]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Train ordinal and CatBoost comparisons")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "output")
    parser.add_argument("--algorithm", choices=["all", "ordinal_logistic", "catboost"], default="all")
    args = parser.parse_args()
    selected = ("ordinal_logistic", "catboost") if args.algorithm == "all" else (args.algorithm,)
    report = run(args.input, args.output, algorithms=selected)
    print(f"Trained {len(report['experiments'])} experiments. Report: {args.output / 'report.md'}")
