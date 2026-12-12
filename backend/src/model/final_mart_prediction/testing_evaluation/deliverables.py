"""Build reviewable evidence from saved held-out predictions; never fit a model."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import PrecisionRecallDisplay, RocCurveDisplay

MODEL = Path(__file__).resolve().parents[1]
REPO = MODEL.parents[3]
if str(MODEL) not in sys.path:
    sys.path.insert(0, str(MODEL))
from config import KEY
from preprocessing.feature_sets import FEATURE_SETS
from testing_evaluation.v2_evaluation import write_report

COHORTS = {
    "all_scenarios": "All scenarios", "all_youth": "One row: distinct-unit means",
    "all_youth_single_scenario": "One original row: no means",
}
ALGORITHMS = {"ordinal_logistic": "Ordinal Logistic", "xgboost": "XGBoost", "catboost": "CatBoost"}
BLOCKS = {"baseline": "Baseline (3)", "youth_expanded": "Youth + activities (35)", "integrated": "Integrated (42)"}


def markdown(frame):
    data = frame.copy().round(4).fillna("")
    return "\n".join(["| " + " | ".join(map(str, data.columns)) + " |",
                       "| " + " | ".join(["---"] * len(data.columns)) + " |",
                       *["| " + " | ".join(map(str, row)) + " |" for row in data.itertuples(index=False, name=None)]])


def prediction_frame(directory, name):
    p = pd.read_csv(directory / f"{name}.predictions.local.csv", dtype={KEY: str})
    if p[KEY].duplicated().any():
        raise ValueError("Evidence requires one prediction per youth")
    return p.sort_values(KEY).reset_index(drop=True)


def paired_accuracy_difference(left, right, repeats=2000, seed=42):
    """right minus left, resampling the same held-out youth indices in both runs."""
    if not left[KEY].equals(right[KEY]) or not left.actual.equals(right.actual):
        raise ValueError("Paired uncertainty requires the same youth identities and truth")
    diff = right.predicted.eq(right.actual).astype(float).to_numpy() - left.predicted.eq(left.actual).astype(float).to_numpy()
    rng = np.random.default_rng(seed)
    sampled = np.array([diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(repeats)])
    low, high = np.quantile(sampled, [.025, .975])
    return {"difference_pp": float(100 * diff.mean()), "ci95_low_pp": float(100 * low),
            "ci95_high_pp": float(100 * high), "youth": len(diff), "bootstrap_repeats": repeats}


def build(directory=None):
    directory = Path(directory) if directory else MODEL / "testing_evaluation/v2_run"
    audit = json.loads((directory / "run_audit.json").read_text(encoding="utf-8"))
    verification = json.loads((directory / "verification.json").read_text(encoding="utf-8"))
    expected = {f"{c}__{m}__{f}" for c in COHORTS for m in ALGORITHMS for f in FEATURE_SETS}
    if set(audit["results"]) != expected or verification["experiments_verified"] != len(expected):
        raise ValueError("Verify the complete current run before building delivery evidence")
    if hashlib.sha256(Path(audit["input_path"]).read_bytes()).hexdigest() != audit["input_sha256"]:
        raise ValueError("Source changed after training")
    output = directory / "evidence"; output.mkdir(exist_ok=True)
    rows, per_class, chosen, differences = [], [], {}, []
    for name, r in audit["results"].items():
        m = r["test"]
        rows.append({"run": name, "representation": r["cohort"], "model": r["algorithm"],
                     "feature_set": r["feature_set"], "feature_count": len(r["features"]),
                     "cv_accuracy": r["cv_accuracy"], "test_accuracy": m["accuracy"],
                     "macro_f1": m["macro_f1"], "positive_recall": m["class_recall"]["positive"],
                     "roc_auc_negative": m["roc_auc_negative"], "average_precision_negative": m["average_precision_negative"],
                     "log_loss": m["log_loss"], "brier_negative": m["brier_negative"]})
        for label in ("positive", "negative"):
            per_class.append({"run": name, "class": label, "support": m["support"][label],
                              "precision": m["class_precision"][label], "recall": m["class_recall"][label],
                              "f1": m["class_f1"][label]})
    scores = pd.DataFrame(rows)
    scores.to_csv(output / "model_scores.csv", index=False)
    pd.DataFrame(per_class).to_csv(output / "per_class_metrics.csv", index=False)
    for cohort in COHORTS:
        candidates = {n: r for n, r in audit["results"].items() if r["cohort"] == cohort}
        chosen[cohort] = max(candidates, key=lambda n: (candidates[n]["cv_accuracy"], candidates[n]["cv_macro_f1"]))
        for algorithm in ALGORITHMS:
            left = prediction_frame(directory, f"{cohort}__{algorithm}__youth_expanded")
            right = prediction_frame(directory, f"{cohort}__{algorithm}__integrated")
            differences.append({"representation": cohort, "model": algorithm,
                                "contrast": "integrated minus youth_expanded", **paired_accuracy_difference(left, right)})
    diffs = pd.DataFrame(differences)
    diffs.to_csv(output / "paired_feature_comparisons.csv", index=False)
    selected = scores.loc[scores.run.isin(chosen.values())].copy()
    selected.to_csv(output / "cv_selected_models.csv", index=False)
    pd.DataFrame([{"representation": c, **r} for c, r in audit["cohorts"].items()]).to_csv(output / "dataset_summary.csv", index=False)
    catalog = pd.read_csv(REPO / "sql/gold/docs/final_mart/feature_catalog.csv")
    features = []
    for block, columns in FEATURE_SETS.items():
        for col in columns:
            entry = catalog.loc[catalog.column.eq(col)].iloc[0]
            features.append({"feature_set": block, "column": col, "role": entry["role"],
                             "unit": entry["unit_or_type"], "source": entry["source_and_derivation"],
                             "missing_rule": entry["missing_and_semantic_rule"]})
    pd.DataFrame(features).to_csv(output / "model_feature_catalog.csv", index=False)
    pd.DataFrame([{"target": "Q7", "class": "positive", "source_codes": "1,2"},
                  {"target": "Q7", "class": "negative", "source_codes": "4,5"},
                  {"target": "Q7", "class": "excluded", "source_codes": "3,missing,unresolved"}]).to_csv(output / "target_catalog.csv", index=False)
    fig, axes = plt.subplots(1, 3, figsize=(16, 5), sharey=True)
    for ax, (cohort, label) in zip(axes, COHORTS.items()):
        data = scores.loc[scores.representation.eq(cohort)]
        for offset, (block, title) in enumerate(BLOCKS.items()):
            values = [data.loc[data.model.eq(m) & data.feature_set.eq(block), "test_accuracy"].iloc[0] for m in ALGORITHMS]
            ax.bar(np.arange(3) + (offset - 1) * .25, values, .25, label=title)
        ax.set_xticks(np.arange(3), list(ALGORITHMS.values()), rotation=20)
        ax.set_title(label); ax.set_ylim(0, 1); ax.set_ylabel("Held-out youth accuracy")
    axes[0].legend(fontsize=8); fig.tight_layout()
    fig.savefig(output / "model_comparison.png", dpi=180); plt.close(fig)
    for kind in ("roc", "pr"):
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
        for ax, (cohort, label) in zip(axes, COHORTS.items()):
            name = chosen[cohort]; r = audit["results"][name]; pred = prediction_frame(directory, name)
            y = pred.actual.eq(2).astype(int)
            if kind == "roc":
                RocCurveDisplay.from_predictions(y, pred.p_negative, ax=ax, name=ALGORITHMS[r["algorithm"]])
                ax.plot([0, 1], [0, 1], linestyle="--", color="grey", linewidth=1)
                ax.set_xlabel("False positive rate (event: negative impact)")
                ax.set_ylabel("Recall of negative perceived impact")
            else:
                PrecisionRecallDisplay.from_predictions(y, pred.p_negative, ax=ax, name=ALGORITHMS[r["algorithm"]])
                ax.axhline(y.mean(), linestyle="--", color="grey", linewidth=1)
                ax.set_xlabel("Recall of negative perceived impact")
                ax.set_ylabel("Precision of negative perceived impact")
            ax.set_title(label); ax.set_xlim(0, 1); ax.set_ylim(0, 1.03)
        fig.suptitle("CV-selected models; event = negative perceived impact, not diagnosis", fontsize=10)
        fig.tight_layout(); fig.savefig(output / f"{kind}_curves.png", dpi=180); plt.close(fig)
    shown = selected[["representation", "model", "feature_set", "cv_accuracy", "test_accuracy", "roc_auc_negative", "macro_f1", "positive_recall"]].copy()
    shown["roc_auc_negative"] = shown["roc_auc_negative"].map(lambda n: f"{n:.3f}")
    for col in ("cv_accuracy", "test_accuracy", "macro_f1", "positive_recall"):
        shown[col] = shown[col].map(lambda n: f"{n:.2%}")
    lines = ["# Machine Learning delivery evidence", "",
             f"Input SHA-256: `{audit['input_sha256']}`. Generated from {len(expected)} verified saved evaluations; no retraining.", "",
             "## Dataset and target", "",
             "The complete export has 62 columns, 23,553 scenarios and 10,047 youths. Binary fitting uses 6,579 youths: 5,262 train / 1,317 test. All three representations use identical respondent assignments.",
             "Q7 positive combines source codes 1/2; negative combines 4/5. Neutral/missing are excluded from fitting and retained in descriptive EDA. This is perceived impact, not diagnosis.", "",
             "## Research comparison and estimator rationale", "",
             "Compare usage/demographic baseline, expanded youth responses/activity hours, and the same youth fields plus independent-group context. Representation comparisons test repeated-row weighting, distinct-unit means and a fixed original scenario.",
             "Ordinal Logistic is the simpler cumulative-logit reference, used here in its binary special case. Its hours spline permits a nonlinear duration relationship. XGBoost and CatBoost test flexible tabular feature interactions using the same respondents and predefined feature blocks.",
             "CatBoost currently receives one-hot encoded features; native categorical processing is not claimed. No Deep Learning model is required by the alternative ML/DL/AI deliverable.", "",
             "## Preprocessing and selection", "",
             "Numeric medians, nominal/survey one-hot encoding, and ordinal-only scaling/spline are fitted on training folds only. All-null training numeric features use the recorded retained-zero fallback. No outlier deletion, SMOTE or test-based threshold search is performed.",
             "Three-fold youth-level CV selects parameters by accuracy with Macro-F1 tie-break. Repeated scenarios stay with their respondent. Probabilities are averaged per youth before CV/test scoring. The single-original-row variant uses a target-independent seed-42 hash, without averaging feature values.", "",
             "## CV-selected models", "", markdown(shown), "",
             "![Model comparison](model_comparison.png)", "",
             "## Performance definitions", "",
             "Accuracy is the fraction of correctly classified youths. Precision measures correctness within a predicted class; recall measures the fraction recovered within an actual class. F1 balances precision/recall; Macro-F1 averages class F1 equally.",
             "ROC-AUC measures score ordering; average precision summarizes precision-recall performance. These recorded probability metrics use negative perceived impact as the event. Log loss and Brier assess probability quality; smaller is better. Per-class scores/support remain in per_class_metrics.csv, including both classes.",
             "The positive-recall maximum displayed in the interface is an observed test summary among candidates, not the model-selection criterion. A high positive recall alone does not establish good two-class performance.", "",
             "![ROC](roc_curves.png)", "", "![Precision-recall](pr_curves.png)", "",
             "## Feature-block comparison and uncertainty", "",
             "The table compares integrated versus expanded youth features within each algorithm and representation. Values are percentage-point differences in test accuracy. Paired percentile bootstrap uses the same youth indices, 2,000 draws and seed 42; intervals describe sampling uncertainty conditional on the fixed fitted models and test set, not new external validation.", "",
             markdown(diffs[["representation", "model", "difference_pp", "ci95_low_pp", "ci95_high_pp"]]), "",
             "Do not infer a consistent benefit from a tiny point difference. CV, test and bootstrap outcomes are not interchangeable selection criteria.", "",
             "## Limitations and external comparison", "",
             "External group summaries are not verified measurements of these same youths. Age is excluded from the fixed feature blocks; source coverage and partially verified battery wording limit interpretation. Numeric associations and classification do not establish causation.",
             "Historical participants have been inspected previously, so this is not a newly untouched external cohort. The pipeline prevents respondent overlap and train-statistic leakage within the recorded protocol; it does not erase prior test-set reuse.",
             "A numerical literature benchmark remains pending verification of matching target, population, split and metric. No paper score or claim of superiority is invented. The comparison readiness table records this unresolved requirement.", "",
             "## Reproduce", "", "```powershell",
             "python backend/src/model/final_mart_prediction/testing_evaluation/verify_v2_run.py",
             "python backend/src/model/final_mart_prediction/testing_evaluation/deliverables.py", "```", ""]
    (output / "report.md").write_text("\n".join(lines), encoding="utf-8")
    from markdown_it import MarkdownIt
    html = MarkdownIt("commonmark").enable("table").render("\n".join(lines))
    (output / "report.html").write_text('<meta charset="utf-8"><style>body{font-family:Arial;margin:30px}table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:5px}img{max-width:100%}</style>' + html, encoding="utf-8")
    pd.DataFrame([{"source": label, "paper_and_result": "pending verified primary source", "comparability_required": "same target/population/split/metric or explicitly qualitative", "numeric_benchmark_status": "not claimed"}
                  for label in ("FL579 youth/parents", "UKHLS", "Mendeley cognition", "Interruption experiment")]).to_csv(output / "literature_comparison_readiness.csv", index=False)
    files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in output.iterdir() if p.is_file() and p.name != "manifest.json"}
    manifest = {"input_sha256": audit["input_sha256"], "evaluations": len(expected), "cv_selected": chosen,
                "prediction_unit": "distinct youth", "bootstrap_seed": 42, "bootstrap_draws": 2000,
                "model_fitting_performed": False, "files_sha256": files}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    write_report(audit, directory)
    (REPO / "docs/FINAL_ANALYSIS_V2.md").write_text((directory / "report.md").read_text(encoding="utf-8") +
        "\n\n## Delivery evidence\n\nSee [the evaluation guide](../backend/src/model/final_mart_prediction/testing_evaluation/README.md) for the executed notebooks, PNG figures, catalogs, CSV metrics and paired comparisons. All current pipelines and source fingerprints are verified.\n", encoding="utf-8")
    print(f"Evidence built from {len(expected)} verified evaluations: {output}")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    build(parser.parse_args().output)
