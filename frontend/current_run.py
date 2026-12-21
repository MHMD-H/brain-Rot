"""Single V2 artifact contract shared by pages and the local-language-model client."""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL_ROOT = ROOT / "backend/src/model/final_mart_prediction"
RUN_DIR = MODEL_ROOT / "testing_evaluation/v2_run"
AUDIT = RUN_DIR / "run_audit.json"
COHORTS = {
    "all_scenarios": "All scenarios",
    "all_youth": "One youth row - group means",
    "all_youth_single_scenario": "One original row - no averaging",
}
FEATURE_LABELS = {
    "baseline": "Baseline (3)",
    "youth_expanded": "Youth + activity hours (35)", "integrated": "Youth + external context (42)",
}
MODEL_LABELS = {"ordinal_logistic": "Ordinal Logistic", "xgboost": "XGBoost", "catboost": "CatBoost"}


class RunUnavailable(ValueError):
    pass


def load_run():
    try:
        audit = json.loads(AUDIT.read_text(encoding="utf-8"))
        expected = {f"{c}__{m}__{f}" for c in COHORTS for m in MODEL_LABELS for f in FEATURE_LABELS}
        if set(audit["results"]) != expected or set(audit["cohorts"]) != set(COHORTS):
            raise RunUnavailable("The V2 comparison matrix is incomplete. Expected 27 recorded evaluations.")
        source = Path(audit["input_path"])
        if source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest() != audit["input_sha256"]:
            raise RunUnavailable("The V2 input changed after training. Regenerate and verify the V2 run.")
        return audit
    except (OSError, KeyError, json.JSONDecodeError) as exc:
        raise RunUnavailable("The current V2 run audit is missing or unreadable.") from exc


def cv_choice(audit, cohort):
    candidates = [name for name, r in audit["results"].items() if r["cohort"] == cohort]
    return max(candidates, key=lambda name: (audit["results"][name]["cv_accuracy"],
                                           audit["results"][name]["cv_macro_f1"]))


def summary(audit):
    """Compact aggregate evidence; no IDs, private paths, predictions or CV rows."""
    selected = {c: cv_choice(audit, c) for c in COHORTS}
    positive_max = {c: max((n for n, r in audit["results"].items() if r["cohort"] == c),
                           key=lambda n: audit["results"][n]["test"]["class_recall"]["positive"]) for c in COHORTS}
    return {
        "source": Path(audit["input_path"]).name, "input_sha256": audit["input_sha256"],
        "source_rows": audit["source_audit"]["source_rows"],
        "source_youth": audit["source_audit"]["unique_youth"],
        "target": "Q7 positive=1/2, negative=4/5; neutral and unresolved excluded",
        "selection_metric": "3-fold youth CV accuracy, Macro-F1 tie-break; test does not select candidates",
        "population": "All eligible 16-18 youths, including complete and incomplete linkage",
        "representations": COHORTS, "cohorts": audit["cohorts"],
        "feature_sets": FEATURE_LABELS,
        "cv_selected_runs": selected,
        "highest_positive_recall": {c: {"run": name,
            "test_positive_recall": audit["results"][name]["test"]["class_recall"]["positive"],
            "role": "descriptive observed maximum, not the CV selection criterion"} for c, name in positive_max.items()},
        "cv_selected_evaluations": {cohort: {
            "algorithm": audit["results"][name]["algorithm"],
            "feature_set": audit["results"][name]["feature_set"],
            "feature_count": len(audit["results"][name]["features"]),
            "cv_accuracy": audit["results"][name]["cv_accuracy"],
            "test_accuracy": audit["results"][name]["test"]["accuracy"],
            "test_roc_auc": audit["results"][name]["test"]["roc_auc_negative"],
            "test_macro_f1": audit["results"][name]["test"]["macro_f1"],
            "test_youth": audit["results"][name]["test"]["youth"],
        } for cohort, name in selected.items()},
        "evaluation_unit": "One vote per held-out youth; mean probabilities for repeated scenarios",
        "single_row_policy": audit["single_scenario_selection"],
        "live_sql_reconciled": False,
        "limitations": ["Independent-group context is not a measurement of the same youth.",
                        "All representations share train/test youths; no causal or clinical claims.",
                        "Historical participants were reused; this is not new external validation."],
        "experiments": {name: {
            "algorithm": r["algorithm"], "representation": r["cohort"], "feature_set": r["feature_set"],
            "cv_accuracy": round(r["cv_accuracy"], 6), "cv_macro_f1": round(r["cv_macro_f1"], 6),
            "test": {"accuracy": round(r["test"]["accuracy"], 6),
                     "roc_auc": round(r["test"]["roc_auc_negative"], 6),
                     "macro_f1": round(r["test"]["macro_f1"], 6),
                     "class_recall": r["test"]["class_recall"]},
        } for name, r in audit["results"].items()},
    }


def training_defaults(cohort, features):
    data = pd.read_csv(RUN_DIR / "prepared_datasets" / f"{cohort}.csv",
                       dtype={"fl579_youth_respondent_id": str, "_linkage_pattern": str})
    train = data.loc[data["split"].eq("train")]
    defaults = {}
    options = {}
    for col in features:
        values = train[col].dropna()
        nominal = col in {"country", "gender_group", "youth_perceived_social_time_code",
                          "youth_primary_social_reason_code"} or col.endswith("_selected")
        defaults[col] = (values.mode().iloc[0] if nominal else float(values.median())) if len(values) else ("Unknown" if col in {"country", "gender_group"} else 0.)
        if nominal:
            options[col] = sorted(values.unique().tolist())
    return defaults, options


def model_path(name):
    path = RUN_DIR / "models" / f"{name}.joblib"
    if not path.is_file():
        raise RunUnavailable("The selected fitted V2 pipeline is missing. Recreate the local model artifacts.")
    if str(MODEL_ROOT) not in sys.path:
        sys.path.insert(0, str(MODEL_ROOT))
    return path
