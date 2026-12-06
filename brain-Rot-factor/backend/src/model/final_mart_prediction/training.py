"""Leakage-safe training and multi-cohort comparison for FL579 youth Q7 prediction."""

import json
import platform
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_score, train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline

try:
    from catboost import CatBoostClassifier
except ImportError:  # Optional dependency; HGB provides native gradient-boosted fallback
    CatBoostClassifier = None

if __package__:
    from .config import (
        BASELINE, FOLDS, INTEGRATED, KEY, MART_EXTENDED_NUMERIC, SEED,
        TARGET, TEST_FRACTION, YOUTH_NOMINAL, resolve_optional_path,
    )
    from .data import FinalMartData
    from .evaluation import evaluate, paired_bootstrap
    from .ordinal import OrdinalDecompositionClassifier, OrdinalLogistic, SoftVotingEnsemble
    from .preprocessing import make_enriched_preprocessor, make_preprocessor, numeric_distribution
    from .raw_features import build_raw_youth_features
else:
    from config import (
        BASELINE, FOLDS, INTEGRATED, KEY, MART_EXTENDED_NUMERIC, SEED,
        TARGET, TEST_FRACTION, YOUTH_NOMINAL, resolve_optional_path,
    )
    from data import FinalMartData
    from evaluation import evaluate, paired_bootstrap
    from ordinal import OrdinalDecompositionClassifier, OrdinalLogistic, SoftVotingEnsemble
    from preprocessing import make_enriched_preprocessor, make_preprocessor, numeric_distribution
    from raw_features import build_raw_youth_features


def split_youth(eligible):
    if eligible[KEY].duplicated().any():
        raise ValueError("Split requires one row per youth")
    train, test = train_test_split(
        eligible, test_size=TEST_FRACTION, random_state=SEED, stratify=eligible[TARGET]
    )
    if set(train[KEY]) & set(test[KEY]):
        raise AssertionError("Youth crossed train/test boundary")
    return train.copy(), test.copy()


def _make_five_class_models(num_cols, ohe_cols, te_cols, te_folds=5):
    def _prep():
        return make_enriched_preprocessor(num_cols, ohe_cols, te_cols, seed=SEED, te_folds=te_folds)

    hgb = HistGradientBoostingClassifier(
        max_depth=6, learning_rate=0.04, max_iter=400,
        min_samples_leaf=35, l2_regularization=4.0, random_state=SEED,
    )
    ord_hgb = OrdinalDecompositionClassifier(
        max_depth=6, learning_rate=0.04, max_iter=350,
        min_samples_leaf=30, l2_regularization=3.0, random_state=SEED,
    )
    lr = LogisticRegression(C=0.1, max_iter=1000)
    mlp = MLPClassifier(
        hidden_layer_sizes=(128, 64), alpha=2.0, max_iter=200,
        early_stopping=True, random_state=SEED,
    )
    return {
        "logistic_regression": Pipeline([("preprocess", _prep()), ("model", lr)]),
        "hist_gradient_boosting": Pipeline([("preprocess", _prep()), ("model", hgb)]),
        "ordinal_decomposition_hgb": Pipeline([("preprocess", _prep()), ("model", ord_hgb)]),
        "mlp": Pipeline([("preprocess", _prep()), ("model", mlp)]),
    }


def _make_binary_or_three_class_model(num_cols, ohe_cols, te_cols, te_folds=5):
    prep = make_enriched_preprocessor(num_cols, ohe_cols, te_cols, seed=SEED, te_folds=te_folds)
    ensemble = SoftVotingEnsemble(
        estimators=[
            (
                "hgb",
                HistGradientBoostingClassifier(
                    max_depth=6, learning_rate=0.04, max_iter=400,
                    min_samples_leaf=30, l2_regularization=3.0, random_state=SEED,
                ),
            ),
            ("lr", LogisticRegression(C=0.1, max_iter=1000)),
        ],
        weights=[0.65, 0.35],
    )
    return Pipeline([("preprocess", prep), ("model", ensemble)])


def _run_cohort_suite(cohort_name, df_cohort, include_mart_context, out_dir, save_models=True):
    """Evaluate 5-class, 3-class, and binary tasks on one fixed youth-disjoint split."""
    train, test = split_youth(df_cohort)
    X_train_df, num_cols, ohe_cols, te_cols = build_raw_youth_features(
        train, include_mart_context=include_mart_context
    )
    X_test_df, _, _, _ = build_raw_youth_features(
        test, include_mart_context=include_mart_context
    )
    X_test_df = X_test_df[X_train_df.columns]

    y_train = train[TARGET].astype(int).to_numpy()
    y_test = test[TARGET].astype(int).to_numpy()
    min_class = int(pd.Series(y_train).value_counts().min())
    te_folds = max(2, min(5, min_class))
    cv = StratifiedKFold(n_splits=min(FOLDS, min_class), shuffle=True, random_state=SEED)

    suite = {
        "cohort": cohort_name,
        "total_youth": int(len(df_cohort)),
        "train_youth": int(len(train)),
        "test_youth": int(len(test)),
        "feature_count": int(X_train_df.shape[1]),
        "tasks": {"five_class": {}, "three_class": {}, "binary_negative_risk": {}, "binary_polarity": {}},
    }

    # 1. 5-class models (fit each once; build soft ensemble from the fitted pipelines)
    five_models = _make_five_class_models(num_cols, ohe_cols, te_cols, te_folds=te_folds)
    fitted_pipes = {}
    for algo_name, pipe in five_models.items():
        if algo_name == "logistic_regression" and len(train) >= 100:
            cv_acc = float(cross_val_score(pipe, X_train_df, y_train, cv=cv, scoring="accuracy").mean())
            cv_f1 = float(cross_val_score(pipe, X_train_df, y_train, cv=cv, scoring="f1_macro").mean())
        else:
            cv_acc, cv_f1 = None, None
        pipe.fit(X_train_df, y_train)
        fitted_pipes[algo_name] = pipe
        metrics = evaluate(pipe, X_test_df, y_test, classes=(1, 2, 3, 4, 5))
        if cv_acc is not None:
            metrics["train_cv_accuracy"] = cv_acc
            metrics["train_cv_macro_f1"] = cv_f1
        suite["tasks"]["five_class"][algo_name] = metrics

    soft_ens = SoftVotingEnsemble(
        estimators=[
            ("hgb", fitted_pipes["hist_gradient_boosting"]),
            ("ord_hgb", fitted_pipes["ordinal_decomposition_hgb"]),
            ("lr", fitted_pipes["logistic_regression"]),
            ("mlp", fitted_pipes["mlp"]),
        ],
        weights=[0.35, 0.25, 0.25, 0.15],
        prefitted=True,
    ).fit(X_train_df, y_train)
    suite["tasks"]["five_class"]["soft_ensemble"] = evaluate(soft_ens, X_test_df, y_test, classes=(1, 2, 3, 4, 5))

    best_5_name = max(suite["tasks"]["five_class"], key=lambda k: suite["tasks"]["five_class"][k]["accuracy"])
    best_5_model = soft_ens if best_5_name == "soft_ensemble" else fitted_pipes[best_5_name]
    if save_models:
        joblib.dump(best_5_model, out_dir / f"{cohort_name}_5class_{best_5_name}.local.joblib")

    # 2. 3-class sentiment: Positive (1-2 -> 1), Neutral (3 -> 2), Negative (4-5 -> 3)
    sentiment_map = {1: 1, 2: 1, 3: 2, 4: 3, 5: 3}
    y_tr_3 = np.array([sentiment_map[v] for v in y_train], dtype=int)
    y_te_3 = np.array([sentiment_map[v] for v in y_test], dtype=int)
    pipe_3 = _make_binary_or_three_class_model(num_cols, ohe_cols, te_cols, te_folds=te_folds)
    pipe_3.fit(X_train_df, y_tr_3)
    suite["tasks"]["three_class"]["soft_ensemble"] = evaluate(pipe_3, X_test_df, y_te_3, classes=(1, 2, 3))

    # 3. Binary negative-impact screening: Negative (4-5 -> 1) vs Non-negative (1-3 -> 0)
    y_tr_neg = (y_train >= 4).astype(int)
    y_te_neg = (y_test >= 4).astype(int)
    pipe_neg = _make_binary_or_three_class_model(num_cols, ohe_cols, te_cols, te_folds=te_folds)
    pipe_neg.fit(X_train_df, y_tr_neg)
    suite["tasks"]["binary_negative_risk"]["soft_ensemble"] = evaluate(pipe_neg, X_test_df, y_te_neg, classes=(0, 1))
    if save_models:
        joblib.dump(pipe_neg, out_dir / f"{cohort_name}_binary_negative_risk.local.joblib")

    # 4. Binary polarity (excluding neutral): Negative (4-5 -> 0) vs Positive (1-2 -> 1)
    tr_mask = y_train != 3
    te_mask = y_test != 3
    y_tr_pol = (y_train[tr_mask] <= 2).astype(int)
    y_te_pol = (y_test[te_mask] <= 2).astype(int)
    pol_min_class = int(pd.Series(y_tr_pol).value_counts().min())
    pipe_pol = _make_binary_or_three_class_model(num_cols, ohe_cols, te_cols, te_folds=max(2, min(5, pol_min_class)))
    pipe_pol.fit(X_train_df.iloc[tr_mask], y_tr_pol)
    suite["tasks"]["binary_polarity"]["soft_ensemble"] = evaluate(pipe_pol, X_test_df.iloc[te_mask], y_te_pol, classes=(0, 1))
    if save_models:
        joblib.dump(pipe_pol, out_dir / f"{cohort_name}_binary_polarity.local.joblib")

    print(f"[Cohort {cohort_name}] done: 5-class best={best_5_name} ({suite['tasks']['five_class'][best_5_name]['accuracy']:.4f}), "
          f"binary_polarity={suite['tasks']['binary_polarity']['soft_ensemble']['accuracy']:.4f}", flush=True)
    return suite


def _run_mart_only_all_youth(eligible_all):
    """Benchmark what final-mart.csv alone can reach when ages 16-18 are retained."""
    train, test = split_youth(eligible_all)
    y_train = train[TARGET].astype(int).to_numpy()
    y_test = test[TARGET].astype(int).to_numpy()
    num_cols = [c for c in MART_EXTENDED_NUMERIC if c in train and train[c].notna().any()]
    cols = [*num_cols, *[c for c in YOUTH_NOMINAL if c in train]]
    dist = numeric_distribution(train, num_cols)
    prep = make_preprocessor(dist, scale=True)
    results = {}
    for name, clf in (
        ("logistic_regression", LogisticRegression(C=0.1, max_iter=1000)),
        ("hist_gradient_boosting", HistGradientBoostingClassifier(
            max_depth=3, min_samples_leaf=50, l2_regularization=10.0,
            max_iter=150, learning_rate=0.04, random_state=SEED,
        )),
    ):
        pipe = Pipeline([("preprocess", prep), ("model", clf)])
        pipe.fit(train[cols], y_train)
        results[name] = evaluate(pipe, test[cols], y_test, classes=(1, 2, 3, 4, 5))
    return {
        "cohort": "final_mart_all_youth_mart_only",
        "total_youth": int(len(eligible_all)),
        "train_youth": int(len(train)),
        "test_youth": int(len(test)),
        "feature_count": int(len(cols)),
        "models": results,
    }


def run(
    path,
    output,
    audit_only=False,
    algorithms=("ordinal_logistic", "hist_gradient_boosting"),
    raw_youth_path=None,
    auto_discover_raw=True,
):
    allowed_algos = {"ordinal_logistic", "catboost", "hist_gradient_boosting"}
    if not algorithms or set(algorithms) - allowed_algos:
        raise ValueError(f"Choose algorithms from {sorted(allowed_algos)}")
    if "catboost" in algorithms and CatBoostClassifier is None:
        raise ImportError("catboost is not installed; use 'hist_gradient_boosting' or install catboost")

    data = FinalMartData(path)
    source = data.load()
    report = {
        "source": "main-db.gold.v_five_source_final_mart export",
        "source_reconciled_to_live_gold": False,
        "analytical_assumption": (
            "Each FL579 youth and matched independent source-group summaries form one course analytical record; "
            "when raw ZA9166 youth survey rows are joined on uniqid, individual FL579 predictors remain strictly within-person."
        ),
        "q7_order": {
            "1": "very positive", "2": "rather positive", "3": "neutral",
            "4": "rather negative", "5": "very negative",
        },
        "input_audit": data.audit(source),
    }
    matched, stages = data.select_cohort(source)
    youth, aggregation = data.aggregate_youth(matched)
    eligible, eligibility = data.select_features(youth)
    report.update({
        "filter_stages": stages,
        "aggregation": aggregation,
        "eligibility": eligibility,
        "excluded_feature_groups": (
            "IDs, Q7, source counts, match flags (in matched baseline), survey weights, "
            "outcome-like parent perceived-impact mean (in matched Phase 10 comparison), and youth hours band."
        ),
    })

    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    if audit_only:
        audit_out = out / "audit"
        audit_out.mkdir(parents=True, exist_ok=True)
        _save_report(audit_out, report)
        return report

    # Phase 10 matched_age18 comparison (mart-only baseline vs integrated)
    train, test = split_youth(eligible)
    y_train = train[TARGET].astype(int).to_numpy()
    y_test = test[TARGET].astype(int).to_numpy()
    smallest = int(pd.Series(y_train).value_counts().min())
    if smallest < FOLDS:
        raise ValueError(f"Training class support {smallest} is below {FOLDS} CV folds")

    split = {
        "seed": SEED,
        "test_fraction": TEST_FRACTION,
        "train_youth": train[KEY].astype(str).tolist(),
        "test_youth": test[KEY].astype(str).tolist(),
    }
    (out / "split_ids.local.json").write_text(json.dumps(split, indent=2), encoding="utf-8")
    report["split"] = {
        "seed": SEED,
        "test_fraction": TEST_FRACTION,
        "train_youth": len(train),
        "test_youth": len(test),
        "train_class_support": pd.Series(y_train).value_counts().sort_index().to_dict(),
        "test_class_support": pd.Series(y_test).value_counts().sort_index().to_dict(),
    }
    report["versions"] = {
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "scikit_learn": sklearn.__version__,
        "scipy": scipy.__version__,
        "catboost": __import__("catboost").__version__ if CatBoostClassifier is not None else "not_installed",
    }
    report["cv"] = {"folds": FOLDS, "stratified": True, "shuffle": True, "seed": SEED, "scoring": "f1_macro"}
    cv = StratifiedKFold(n_splits=FOLDS, shuffle=True, random_state=SEED)
    predictions = {}
    report["experiments"] = {}

    for algorithm in algorithms:
        for feature_set, columns in (("baseline", BASELINE), ("integrated", INTEGRATED)):
            numeric = [c for c in columns if c not in YOUTH_NOMINAL]
            distribution = numeric_distribution(train, numeric)
            preprocessor = make_preprocessor(distribution, scale=(algorithm == "ordinal_logistic"))
            if algorithm == "ordinal_logistic":
                classifier = OrdinalLogistic()
                grid = {"model__C": [0.1, 1.0]}
            elif algorithm == "catboost":
                classifier = CatBoostClassifier(
                    loss_function="MultiClass", verbose=False,
                    random_seed=SEED, thread_count=2, allow_writing_files=False,
                )
                grid = {"model__depth": [4, 6], "model__iterations": [150], "model__learning_rate": [0.05]}
            else:
                classifier = HistGradientBoostingClassifier(random_state=SEED)
                grid = {
                    "model__max_depth": [4, 6],
                    "model__max_iter": [150],
                    "model__learning_rate": [0.05],
                }
            pipeline = Pipeline([("preprocess", preprocessor), ("model", classifier)])
            search = GridSearchCV(
                pipeline, grid, cv=cv, scoring="f1_macro", refit=True, n_jobs=1, error_score="raise"
            )
            search.fit(train[list(columns)], y_train)
            frozen = search.best_estimator_
            name = f"{algorithm}_{feature_set}"
            predictions[name] = np.asarray(frozen.predict(test[list(columns)])).reshape(-1).astype(int)
            metrics = evaluate(frozen, test[list(columns)], y_test)
            report["experiments"][name] = {
                "features": columns,
                "numeric_training_audit": distribution,
                "candidate_grid": grid,
                "selected_parameters": search.best_params_,
                "best_cv_macro_f1": float(search.best_score_),
                "test": metrics,
            }
            joblib.dump(frozen, out / f"{name}.local.joblib")

    report["within_algorithm_comparison"] = {
        algorithm: paired_bootstrap(
            y_test, predictions[f"{algorithm}_baseline"], predictions[f"{algorithm}_integrated"], SEED
        )
        for algorithm in algorithms
    }

    # Expanded final-mart cohort (ages 16-18, N=9,509) — mart-only baseline
    all_youth, _ = data.aggregate_all_youth(source)
    eligible_all, _ = data.select_features(all_youth)
    report["comparisons"] = {
        "final_mart_all_youth_mart_only": _run_mart_only_all_youth(eligible_all),
    }

    # Optional raw ZA9166 youth survey enrichment
    resolved_raw = (
        resolve_optional_path(raw_youth_path, ("ZA9166_youths_v1-0-0.csv",))
        if (raw_youth_path is not None or auto_discover_raw)
        else None
    )
    if resolved_raw is not None:
        raw_df, raw_audit = data.load_raw_youth(resolved_raw)
        report["raw_youth_audit"] = raw_audit

        matched_enriched = data.merge_with_raw(eligible, raw_df)
        mart_all_enriched = data.merge_with_raw(eligible_all, raw_df)
        full_raw_cohort = data.build_full_raw_cohort(raw_df, all_youth)

        report["comparisons"]["matched_age18_enriched"] = _run_cohort_suite(
            "matched_age18_enriched", matched_enriched, include_mart_context=True, out_dir=out, save_models=True
        )
        report["comparisons"]["final_mart_all_youth_enriched"] = _run_cohort_suite(
            "final_mart_all_youth_enriched", mart_all_enriched, include_mart_context=True, out_dir=out, save_models=True
        )
        report["comparisons"]["full_za9166_youth_enriched"] = _run_cohort_suite(
            "full_za9166_youth_enriched", full_raw_cohort, include_mart_context=True, out_dir=out, save_models=True
        )

    _save_report(out, report)
    return report


def _save_report(out, report):
    (out / "report.json").write_text(json.dumps(report, indent=2, default=int), encoding="utf-8")
    lines = [
        "# Final mart predictive analysis",
        "",
        report["analytical_assumption"],
        "",
        "Q7 runs from 1 (very positive) to 5 (very negative). Results are predictive associations, not causal or clinical findings.",
        "",
        (
            f"Source rows: {report['input_audit']['source_rows']}; unique source youths: {report['input_audit']['unique_youth']}; "
            f"fully matched youths: {report['aggregation']['aggregated_youth']}; valid-Q7 youths (matched): {report['eligibility']['eligible_youth']}."
        ),
        "",
        "## Filter stages (Phase 10 4-source matched cohort)",
        "",
    ]
    lines += [f"- {s['filter']}: {s['rows']} rows, {s['youth']} youths" for s in report["filter_stages"]]
    if "experiments" not in report:
        lines += ["", "Numerical model results pending. Run without `--audit-only`."]
    else:
        lines += ["", "## Original Phase 10 baseline (`final-mart.csv` only, matched age-18)", ""]
        for name, result in report["experiments"].items():
            m = result["test"]
            lines.append(
                f"- {name}: accuracy {m['accuracy']:.4f} ({m['correct_predictions']}/{m['evaluated_youth']}), "
                f"macro F1 {m['macro_f1']:.4f}, ordered MAE {m['mae_ordered_codes']:.4f}, within-1 {m['within_1_accuracy']:.4f}"
            )
        if "comparisons" in report:
            mart_all = report["comparisons"].get("final_mart_all_youth_mart_only")
            if mart_all:
                lines += ["", f"## Expanded final-mart cohort (`final-mart.csv` only, N={mart_all['total_youth']}, ages 16–18)", ""]
                for name, m in mart_all["models"].items():
                    lines.append(
                        f"- {name}: accuracy {m['accuracy']:.4f}, macro F1 {m['macro_f1']:.4f}, "
                        f"MAE {m['mae_ordered_codes']:.4f}, within-1 {m['within_1_accuracy']:.4f}"
                    )
            for key in ("matched_age18_enriched", "final_mart_all_youth_enriched", "full_za9166_youth_enriched"):
                suite = report["comparisons"].get(key)
                if not suite:
                    continue
                lines += [
                    "",
                    f"## Enriched with raw `ZA9166_youths_v1-0-0.csv` — `{suite['cohort']}` (N={suite['total_youth']}, features={suite['feature_count']})",
                    "",
                ]
                for algo, m in suite["tasks"]["five_class"].items():
                    lines.append(
                        f"- 5-class `{algo}`: accuracy **{m['accuracy']:.4f}**, macro F1 {m['macro_f1']:.4f}, "
                        f"MAE {m['mae_ordered_codes']:.4f}, within-1 **{m['within_1_accuracy']:.4f}**"
                    )
                m3 = suite["tasks"]["three_class"]["soft_ensemble"]
                lines.append(
                    f"- 3-class sentiment (Pos/Neu/Neg): accuracy **{m3['accuracy']:.4f}** (majority {m3['majority_baseline_accuracy']:.4f}), "
                    f"balanced acc {m3['balanced_accuracy']:.4f}, macro F1 {m3['macro_f1']:.4f}"
                )
                mn = suite["tasks"]["binary_negative_risk"]["soft_ensemble"]
                lines.append(
                    f"- Binary negative risk (4–5 vs 1–3): accuracy **{mn['accuracy']:.4f}** (majority {mn['majority_baseline_accuracy']:.4f}), "
                    f"ROC-AUC {mn.get('roc_auc', 0):.4f}, macro F1 {mn['macro_f1']:.4f}"
                )
                mp = suite["tasks"]["binary_polarity"]["soft_ensemble"]
                lines.append(
                    f"- Binary polarity (Pos 1–2 vs Neg 4–5): accuracy **{mp['accuracy']:.4f}** (majority {mp['majority_baseline_accuracy']:.4f}), "
                    f"balanced acc {mp['balanced_accuracy']:.4f}, ROC-AUC **{mp.get('roc_auc', 0):.4f}**, macro F1 {mp['macro_f1']:.4f}"
                )
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Train baseline and ZA9166-enriched Q7 prediction comparisons")
    parser.add_argument("--input", required=True, help="Path to final-mart.csv")
    parser.add_argument("--raw-youth", default=None, help="Optional path to ZA9166_youths_v1-0-0.csv")
    parser.add_argument("--no-raw", action="store_true", help="Disable auto-discovery of ZA9166_youths_v1-0-0.csv")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "output")
    parser.add_argument(
        "--algorithm",
        choices=["all", "ordinal_logistic", "hist_gradient_boosting", "catboost"],
        default="all",
    )
    args = parser.parse_args()
    if args.algorithm == "all":
        selected = ("ordinal_logistic", "catboost") if CatBoostClassifier is not None else ("ordinal_logistic", "hist_gradient_boosting")
    else:
        selected = (args.algorithm,)
    report = run(
        args.input,
        args.output,
        algorithms=selected,
        raw_youth_path=args.raw_youth,
        auto_discover_raw=not args.no_raw,
    )
    print(f"Trained experiments and cohort comparisons. Report: {args.output / 'report.md'}")
