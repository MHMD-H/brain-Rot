"""Final binary evaluation on all matched scenario rows; four models x two sets."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from priority1.config import BASELINE
from priority2.config import PRIORITY2_INTEGRATED
from priority2.train_binary import run as run_binary

MODELS = ("ordinal_logistic", "ogboost", "xgboost", "catboost")
SETS = {"baseline": BASELINE, "priority2_integrated": PRIORITY2_INTEGRATED}


def matrix_lines(matrix):
    return ["| Actual \\ Predicted | Positive | Negative |",
            "| --- | ---: | ---: |",
            f"| Positive | {matrix[0][0]} | {matrix[0][1]} |",
            f"| Negative | {matrix[1][0]} | {matrix[1][1]} |"]


def build(input_path, existing_dir, output):
    input_path, existing_dir, output = map(Path, (input_path, existing_dir, output))
    output.mkdir(parents=True, exist_ok=True)
    previous = json.loads((existing_dir / "run_audit.local.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(input_path.read_bytes()).hexdigest()
    if previous["input_sha256"] != digest:
        raise ValueError("Earlier repeated-row models used a different final mart")
    xgb = run_binary(input_path, output / "xgboost", algorithms=("xgboost",),
                     policies=("all_scenarios",), feature_sets=SETS)
    before_ids = json.loads((existing_dir / "split_ids.local.json").read_text(encoding="utf-8"))
    xgb_ids = json.loads((output / "xgboost" / "split_ids.local.json").read_text(encoding="utf-8"))
    if before_ids != xgb_ids:
        raise AssertionError("XGBoost must use the exact prior train/test youth split")
    evaluation = {"input_sha256": digest, "source_reconciled_to_live_gold": False,
                  "target_mapping": previous["original_q7_to_binary"],
                  "eligible_youth": previous["eligible_youth"], "eligible_rows": previous["eligible_rows"],
                  "train_youth": previous["train_youth"], "test_youth": previous["test_youth"],
                  "train_rows": previous["train_rows"], "test_rows": previous["test_rows"],
                  "same_split": True, "experiments": {}}
    for model in MODELS:
        for set_name, features in SETS.items():
            key = f"{model}_{set_name}_all_scenarios"
            source = xgb if model == "xgboost" else previous
            experiment = source["experiments"][key]
            if experiment["features"] != list(features):
                raise AssertionError(f"Unexpected feature set for {key}")
            evaluation["experiments"][key] = {
                "features": experiment["features"],
                "selected_parameters": experiment["selected_parameters"],
                "youth_test": experiment["youth_test"],
                "row_test_diagnostic": experiment["row_test_diagnostic"],
                "macro_recall_youth": sum(experiment["youth_test"]["class_recall"].values()) / 2,
                "macro_recall_row": sum(experiment["row_test_diagnostic"]["class_recall"].values()) / 2,
            }
    (output / "final_evaluation.local.json").write_text(json.dumps(evaluation, indent=2), encoding="utf-8")
    lines = ["# Final Q7 binary evaluation: repeated scenario rows", "",
             "Q7 original 1/2 = Positive; 4/5 = Negative. Neutral (3) excluded.",
             f"{evaluation['train_rows']} training rows / {evaluation['train_youth']} youths; "
             f"{evaluation['test_rows']} test rows / {evaluation['test_youth']} youths.",
             "All four models use the same youth-disjoint split and youth-disjoint CV.", "",
             "Primary metrics: one vote per youth after averaging its scenario probabilities.",
             "Row metrics count all repeated scenario rows; row count is not the number of people.", "",
             "| Model | Features | Youth accuracy | Youth macro F1 | Positive recall | Negative recall | Macro recall | Row accuracy | Row macro F1 |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for model in MODELS:
        for set_name in SETS:
            m = evaluation["experiments"][f"{model}_{set_name}_all_scenarios"]
            y, row = m["youth_test"], m["row_test_diagnostic"]
            lines.append(f"| {model} | {set_name} | {y['accuracy']:.3f} | {y['macro_f1']:.3f} | "
                         f"{y['class_recall']['1']:.3f} | {y['class_recall']['2']:.3f} | "
                         f"{m['macro_recall_youth']:.3f} | {row['accuracy']:.3f} | {row['macro_f1']:.3f} |")
    lines.extend(["", "## Confusion matrices", "",
                  "Rows = actual class; columns = predicted class. First matrix counts youths, "
                  "second counts repeated scenario rows.", ""])
    for model in MODELS:
        for set_name in SETS:
            m = evaluation["experiments"][f"{model}_{set_name}_all_scenarios"]
            lines.extend([f"### {model} / {set_name}", "", "Youths:", "",
                          *matrix_lines(m["youth_test"]["confusion_matrix"]), "", "Rows:", "",
                          *matrix_lines(m["row_test_diagnostic"]["confusion_matrix"]), ""])
    lines.extend(["Source: gender-aware locally reconstructed Gold export; live SQL reconciliation pending.",
                  "Mendeley and interruption values are independent group summaries, not youth-level observations.",
                  "The code-1-female/code-2-male Mendeley mapping awaits source-codebook verification."])
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return evaluation


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--existing", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "output_priority2_final_repeated")
    args = parser.parse_args()
    result = build(args.input, args.existing, args.output)
    print(f"Saved final evaluation of {len(result['experiments'])} model/feature-set pairs to {args.output}")
