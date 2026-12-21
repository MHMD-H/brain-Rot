"""Primary metrics count each respondent once, after probability aggregation."""
import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss,
                             confusion_matrix, log_loss, precision_recall_fscore_support,
                             roc_auc_score)
from config import KEY


def youth_predictions(rows, probabilities):
    if rows.groupby(KEY)._binary_target.nunique().gt(1).any():
        raise ValueError("Conflicting youth target")
    values = pd.DataFrame(probabilities, columns=["p_positive", "p_negative"])
    values[KEY] = rows[KEY].to_numpy()
    result = values.groupby(KEY).mean()
    result["actual"] = rows.groupby(KEY)._binary_target.first()
    result["predicted"] = np.argmax(result[["p_positive", "p_negative"]].to_numpy(), axis=1) + 1
    return result.reset_index()


def metrics(predictions):
    y, predicted = predictions.actual, predictions.predicted
    precision, recall, f1, support = precision_recall_fscore_support(y, predicted, labels=[1, 2], zero_division=0)
    negative = y.eq(2).astype(int)
    return {
        "youth": len(predictions), "accuracy": float(accuracy_score(y, predicted)),
        "macro_f1": float(np.mean(f1)),
        "class_precision": dict(zip(("positive", "negative"), precision.tolist())),
        "class_recall": dict(zip(("positive", "negative"), recall.tolist())),
        "class_f1": dict(zip(("positive", "negative"), f1.tolist())),
        "support": dict(zip(("positive", "negative"), support.tolist())),
        "confusion_matrix": confusion_matrix(y, predicted, labels=[1, 2]).tolist(),
        "roc_auc_negative": float(roc_auc_score(negative, predictions.p_negative)),
        "average_precision_negative": float(average_precision_score(negative, predictions.p_negative)),
        "log_loss": float(log_loss(y, predictions[["p_positive", "p_negative"]], labels=[1, 2])),
        "brier_negative": float(brier_score_loss(negative, predictions.p_negative)),
    }


def write_report(audit, output):
    lines = ["# Final mart V2 - three all-youth experiments", "",
             f"Input SHA-256: `{audit['input_sha256']}`", "",
             "Binary Q7: positive=original 1/2; negative=4/5. Neutral/missing excluded.",
             "Independent source-group summaries are not measurements of the same youth.",
             "All experiments contain both fully and incompletely linked youths and share identical respondent-level outer/CV assignments.",
             "Linkage-stratified seed-42 assignments are retained unchanged for comparability; linkage is not a separate training experiment.",
             "all_scenarios retains repeated rows; all_youth averages distinct external units; all_youth_single_scenario selects one intact source row per youth without means.",
             "Single-scenario selection: minimum SHA256 of [seed=42, original youth ID, CRT group, task], independent of target, surrogate IDs, row order and model scores.",
             "Preprocessing uses training-fold median and one-hot; ordinal additionally uses scaling and the original hours spline.",
             "An all-null training numeric feature is retained as zero by keep_empty_features; never filled using test values.",
             "Scenario training retains its existing row weighting; evaluation averages scenario probabilities per youth.",
             "Feature sets: baseline=3, youth_expanded=35, integrated=42.",
             "Age remains excluded to isolate the requested feature changes. Source-group summaries are contextual rather than personal measurements.",
             "Candidate selection: three-fold youth-level accuracy, Macro-F1 tie-break. Test is not used for tuning.",
             "These are re-used historical test participants, not a new untouched external validation cohort.", "",
             f"GPU requested: {audit['gpu_requested']}; CatBoost CPU override: {audit.get('catboost_cpu', False)}.", "",
             "| Population / grain | Train rows | Train youth | Test rows | Test youth |", "|---|---:|---:|---:|---:|"]
    for name, record in audit["cohorts"].items():
        lines.append(f"| {name} | {record['train_rows']} | {record['train_youth']} | {record['test_rows']} | {record['test_youth']} |")
    lines += ["", "## Majority-class reference", "",
              "Predict the majority class observed in training for every test youth.", ""]
    for name, cohort in audit["cohorts"].items():
        available = [r for r in audit["results"].values() if r["cohort"] == name]
        if available:
            support = available[0]["test"]["support"]
            train_counts = {label: cohort[f"{label}_youth"] - count for label, count in support.items()}
            majority = max(train_counts, key=train_counts.get)
            lines.append(f"- {name}: majority={majority}; test accuracy {support[majority] / sum(support.values()):.2%}.")
    lines += ["", "ROC-AUC uses a 0-1 scale and negative perceived impact as the event. It is not the proportion correctly classified. Selection remains CV accuracy.", "",
              "| Experiment | Model | Features | CV accuracy | Test accuracy | ROC-AUC | Macro-F1 | Negative recall |", "|---|---|---|---:|---:|---:|---:|---:|"]
    for record in audit["results"].values():
        m = record["test"]
        lines.append(f"| {record['cohort']} | {record['algorithm']} | {record['feature_set']} | {record['cv_accuracy']:.2%} | {m['accuracy']:.2%} | {m['roc_auc_negative']:.3f} | {m['macro_f1']:.2%} | {m['class_recall']['negative']:.2%} |")
    lines += ["", "## Selection and interpretation", "",
              "All three representations use the same train/test youths. Compare feature changes within a representation and representation changes on these shared youths.",
              "For each population/grain, choose a candidate by CV only; the highest test score is descriptive, not a tuning rule."]
    for name in audit["cohorts"]:
        candidates = [r for r in audit["results"].values() if r["cohort"] == name]
        if candidates:
            best = max(candidates, key=lambda r: (r["cv_accuracy"], r["cv_macro_f1"]))
            lines.append(f"- {name}: CV-selected {best['algorithm']} / {best['feature_set']}; test accuracy {best['test']['accuracy']:.2%}; ROC-AUC {best['test']['roc_auc_negative']:.3f}.")
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        from markdown_it import MarkdownIt
        html = MarkdownIt("commonmark").enable("table").render("\n".join(lines))
        (output / "report.html").write_text(
            '<meta charset="utf-8"><style>body{font-family:Arial;margin:30px}table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:5px}</style>' + html,
            encoding="utf-8")
    except ImportError:
        pass
