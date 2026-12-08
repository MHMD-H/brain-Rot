"""Train on every matched scenario row, but split and score by distinct youth.

Uses exactly the existing gender-aware experiment's youth train/test IDs.
Within CV, every row for a youth stays in the same fold. Test probabilities
are averaged within youth; a separate row-weighted diagnostic is also saved.
"""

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
from sklearn.base import clone
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, mean_absolute_error
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import KEY, TARGET, FLAGS
from data import FinalMartData
from ordinal import OrdinalLogistic
from preprocessing import make_preprocessor, numeric_distribution
from priority1.config import NEW_FIELDS, THREE_CLASS_MAP
from priority1.train import bootstrap_difference
from priority2.config import FEATURE_SETS, MART_COLUMNS, SECOND_FIELDS, PRIORITY2_INTEGRATED

SEED = 42
SETS = {key: FEATURE_SETS[key] for key in ("priority2", "priority2_integrated")}


def metrics(y, predicted, classes=(1, 2, 3)):
    return {"macro_f1": float(f1_score(y, predicted, labels=classes, average="macro", zero_division=0)),
            "accuracy": float(accuracy_score(y, predicted)),
            "ordinal_mae": float(mean_absolute_error(y, predicted)),
            "class_support": {str(c): int(np.sum(y == c)) for c in classes},
            "class_recall": {str(c): float(np.sum((y == c) & (predicted == c)) / max(1, np.sum(y == c)))
                             for c in classes},
            "confusion_matrix": confusion_matrix(y, predicted, labels=classes).tolist()}


def youth_predictions(rows, probabilities, target_map=THREE_CLASS_MAP):
    """Return IDs, original Q7 and predictions in sorted youth-ID order."""
    if probabilities.shape != (len(rows), len(set(target_map.values()))):
        raise ValueError("Expected one class-probability vector per scenario row")
    if not np.isfinite(probabilities).all():
        raise ValueError("Nonfinite predicted probabilities")
    frame = pd.DataFrame(probabilities, index=pd.Index(rows[KEY].astype(str), name=KEY))
    averaged = frame.groupby(level=0, sort=True).mean()
    true = rows.assign(**{KEY: rows[KEY].astype(str)}).groupby(KEY)[TARGET].agg(["first", "nunique"])
    if true["nunique"].gt(1).any():
        raise ValueError("Conflicting target for a repeated youth")
    y = true.loc[averaged.index, "first"].map(target_map).to_numpy(dtype=int)
    return averaged.index.tolist(), y, averaged.to_numpy().argmax(axis=1).astype(int) + 1


def model_grid(algorithm, n_classes=3):
    if algorithm == "ordinal_logistic":
        return OrdinalLogistic(n_classes=n_classes, max_iter=500), ({"model__C": 0.1}, {"model__C": 1.0}), 0
    if algorithm == "ogboost":
        from ogboost import GradientBoostingOrdinal
        return (GradientBoostingOrdinal(n_estimators=100, learning_rate=0.05, random_state=SEED),
                ({"model__n_estimators": 100}, {"model__n_estimators": 200}), 1)
    if algorithm == "catboost":
        return (CatBoostClassifier(loss_function="MultiClass", verbose=False, random_seed=SEED,
                                   thread_count=2, allow_writing_files=False),
                ({"model__depth": 4, "model__iterations": 150, "model__learning_rate": 0.05},
                 {"model__depth": 6, "model__iterations": 150, "model__learning_rate": 0.05}), 0)
    if algorithm == "xgboost":
        from xgboost import XGBClassifier
        if n_classes != 2:
            raise ValueError("This XGBoost configuration is for the binary Q7 task")
        return (XGBClassifier(objective="binary:logistic", eval_metric="logloss",
                              n_estimators=200, learning_rate=0.05, subsample=.9,
                              colsample_bytree=.9, random_state=SEED, n_jobs=2,
                              tree_method="hist"),
                ({"model__max_depth": 3}, {"model__max_depth": 5}), 1)
    raise ValueError(f"Unknown model: {algorithm}")


def run(path, original_dir, output, algorithms=("ordinal_logistic", "ogboost", "catboost")):
    path, original_dir, output = map(Path, (path, original_dir, output))
    data = FinalMartData(path, columns=MART_COLUMNS, feature_columns=PRIORITY2_INTEGRATED)
    source = data.load()
    selected, stages = data.select_cohort(source)
    rows = selected.loc[selected[TARGET].isin(THREE_CLASS_MAP)].copy()
    rows[KEY] = rows[KEY].astype(str)
    if rows.groupby(KEY)[TARGET].nunique(dropna=False).gt(1).any():
        raise ValueError("One youth has conflicting Q7 responses")
    ids = json.loads((original_dir / "split_ids.local.json").read_text(encoding="utf-8"))
    train_ids, test_ids = set(ids["train"]), set(ids["test"])
    if train_ids & test_ids or set(rows[KEY]) != train_ids | test_ids:
        raise ValueError("Repeated-row cohort does not match the previous disjoint-youth split")
    train, test = rows.loc[rows[KEY].isin(train_ids)].copy(), rows.loc[rows[KEY].isin(test_ids)].copy()
    if len(train) + len(test) != len(rows) or train.empty or test.empty:
        raise ValueError("Scenario row split is incomplete")
    youth = train.drop_duplicates(KEY).sort_values(KEY)
    skf = StratifiedKFold(n_splits=3, shuffle=True, random_state=SEED)
    folds = []
    for index_a, index_b in skf.split(youth, youth[TARGET]):
        group_a = set(youth.iloc[index_a][KEY])
        group_b = set(youth.iloc[index_b][KEY])
        if group_a & group_b:
            raise AssertionError("CV leaked a youth across folds")
        ia = np.flatnonzero(train[KEY].isin(group_a).to_numpy())
        ib = np.flatnonzero(train[KEY].isin(group_b).to_numpy())
        folds.append((ia, ib, len(group_a), len(group_b)))
    output.mkdir(parents=True, exist_ok=True)
    audit = {"input_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
             "same_outer_split_as": str(original_dir / "split_ids.local.json"),
             "source_reconciled_to_live_gold": False,
             "filter_stages": stages, "eligible_rows": len(rows), "eligible_youth": rows[KEY].nunique(),
             "train_rows": len(train), "test_rows": len(test),
             "train_youth": len(train_ids), "test_youth": len(test_ids),
             "rows_per_youth": {str(k): int(v) for k, v in rows.groupby(KEY).size().value_counts().sort_index().items()},
             "cv_fold_youth": [{"train": a, "validation": b} for _, _, a, b in folds],
             "experiments": {}, "paired_vs_one_row": {},
             "limitations": ["Scenario rows of one youth share the same Q7 target; rows are not independent people.",
                             "Training rows are unweighted: youths with more matched scenarios influence the fit more.",
                             "Mendeley and interruption summaries refer to independent groups, not these FL579 youths.",
                             "Gender code mapping and local reconstructed Gold export require source/live SQL verification."]}
    audit_path = output / "run_audit.local.json"
    if audit_path.exists():
        previous_audit = json.loads(audit_path.read_text(encoding="utf-8"))
        if (previous_audit["input_sha256"] != audit["input_sha256"]
                or previous_audit["train_youth"] != audit["train_youth"]
                or previous_audit["test_youth"] != audit["test_youth"]):
            raise ValueError("Checkpoint belongs to a different dataset or split")
        audit["experiments"] = previous_audit["experiments"]
        audit["paired_vs_one_row"] = previous_audit["paired_vs_one_row"]
    for algorithm in algorithms:
        for set_name, columns in SETS.items():
            name = f"{algorithm}_{set_name}"
            if name in audit["experiments"] and (output / f"{name}.local.joblib").exists():
                continue
            cols = list(columns)
            survey = [c for c in NEW_FIELDS + SECOND_FIELDS if c in columns]
            numeric = [c for c in columns if c not in (*survey, "country", "gender_group")]
            dist = numeric_distribution(train, numeric)
            for info in dist.values():
                info["imputation"] = "median"
            preprocess = make_preprocessor(dist, scale=algorithm == "ordinal_logistic",
                                           nominal_questions=survey,
                                           spline_columns=("youth_social_media_hours",) if algorithm == "ordinal_logistic" else ())
            estimator, grid, shift = model_grid(algorithm)
            candidate_scores = []
            for params in grid:
                scores = []
                for ia, ib, _, _ in folds:
                    pipe = Pipeline([("preprocess", clone(preprocess)), ("model", clone(estimator))])
                    pipe.set_params(**params)
                    pipe.fit(train.iloc[ia][cols], train.iloc[ia][TARGET].map(THREE_CLASS_MAP).to_numpy(dtype=int) - shift)
                    val = train.iloc[ib]
                    _, truth, prediction = youth_predictions(val, pipe.predict_proba(val[cols]))
                    scores.append(metrics(truth, prediction)["macro_f1"])
                candidate_scores.append({"parameters": params, "fold_youth_macro_f1": scores,
                                         "mean_youth_macro_f1": float(np.mean(scores))})
            chosen = max(candidate_scores, key=lambda x: x["mean_youth_macro_f1"])
            final = Pipeline([("preprocess", clone(preprocess)), ("model", clone(estimator))])
            final.set_params(**chosen["parameters"])
            final.fit(train[cols], train[TARGET].map(THREE_CLASS_MAP).to_numpy(dtype=int) - shift)
            probabilities = final.predict_proba(test[cols])
            unique_ids, truth, youth_pred = youth_predictions(test, probabilities)
            row_truth = test[TARGET].map(THREE_CLASS_MAP).to_numpy(dtype=int)
            row_pred = np.asarray(final.predict(test[cols])).ravel().astype(int) + shift
            previous = joblib.load(original_dir / f"{name}.local.joblib")
            old = data.aggregate_youth(selected.loc[selected[KEY].astype(str).isin(test_ids)])[0]
            old[KEY] = old[KEY].astype(str)
            old = old.set_index(KEY).loc[unique_ids]
            if not np.array_equal(old[TARGET].map(THREE_CLASS_MAP).to_numpy(dtype=int), truth):
                raise AssertionError("Previous one-row and repeated-row target orders differ")
            prior_pred = np.asarray(previous.predict(old[cols])).ravel().astype(int) + shift
            comparison = bootstrap_difference(truth, prior_pred, youth_pred, (1, 2, 3))
            audit["paired_vs_one_row"][name] = comparison
            audit["experiments"][name] = {"features": cols, "cv_candidates": candidate_scores,
                                          "selected_parameters": chosen["parameters"],
                                          "model_converged": getattr(final.named_steps["model"], "converged_", None),
                                          "youth_test": metrics(truth, youth_pred),
                                          "row_test_diagnostic": metrics(row_truth, row_pred),
                                          "one_row_prior_youth_test": metrics(truth, prior_pred)}
            joblib.dump(final, output / f"{name}.local.joblib")
            # Preserve completed experiments if this lengthy run is interrupted.
            (output / "run_audit.local.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    (output / "run_audit.local.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    (output / "split_ids.local.json").write_text(json.dumps(ids, indent=2), encoding="utf-8")
    lines = ["# All linked scenario rows; Q7 three labels", "",
             f"Train: {len(train)} rows / {len(train_ids)} youths; test: {len(test)} rows / {len(test_ids)} youths.", "",
             "| Model | Feature set | Youth macro F1 | Youth accuracy | Row macro F1 | One-row youth macro F1 |",
             "| --- | --- | ---: | ---: | ---: | ---: |"]
    for name, record in audit["experiments"].items():
        y = record["youth_test"]
        lines.append(f"| {name.split('_priority2')[0]} | {name} | {y['macro_f1']:.3f} | {y['accuracy']:.3f} | "
                     f"{record['row_test_diagnostic']['macro_f1']:.3f} | {record['one_row_prior_youth_test']['macro_f1']:.3f} |")
    lines.extend(["", "Primary scores count each youth once after averaging scenario probabilities.",
                  "All train/test and CV splits keep each youth's rows together; the source is a local Gold reconstruction."])
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return audit


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "output_priority2_repeated_rows")
    parser.add_argument("--algorithm", choices=("all", "ordinal_logistic", "ogboost", "catboost"), default="all")
    args = parser.parse_args()
    models = ("ordinal_logistic", "ogboost", "catboost") if args.algorithm == "all" else (args.algorithm,)
    result = run(args.input, args.previous, args.output, algorithms=models)
    print(f"Saved {len(result['experiments'])} repeated-row models to {args.output}")
