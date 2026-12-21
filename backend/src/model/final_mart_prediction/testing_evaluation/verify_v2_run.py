"""Read-only acceptance checks for a complete V2 run and its saved pipelines."""
import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from config import KEY
from preprocessing.validation import load_v2
from preprocessing.cohort import binary_cohort, EXPERIMENTS
from preprocessing.aggregation import experiment_frames
from preprocessing.splitting import make_assignments, apply_assignments
from preprocessing.feature_sets import FEATURE_SETS
from testing_evaluation.v2_evaluation import youth_predictions, metrics


def verify(output):
    output = Path(output)
    audit = json.loads((output / "run_audit.json").read_text(encoding="utf-8"))
    _, source, source_audit = load_v2(audit["input_path"])
    assert audit["input_sha256"] == source_audit["input_sha256"], "Source changed after training"
    expected = {f"{c}__{m}__{f}" for c in EXPERIMENTS
                for m in ("ordinal_logistic", "xgboost", "catboost") for f in FEATURE_SETS}
    assert set(audit["results"]) == expected, "Incomplete model comparison matrix"
    assert set(audit["cohorts"]) == set(EXPERIMENTS), "Unexpected experiment cohort"
    assert {p.stem for p in (output / "models").glob("*.joblib")} == expected, "Unexpected or missing model artifacts"
    assert {p.name for p in (output / "prepared_datasets").glob("*.csv")} == {f"{c}.csv" for c in EXPERIMENTS}
    assert {p.name for p in output.glob("*.predictions.local.csv")} == {f"{r}.predictions.local.csv" for r in expected}
    binary = binary_cohort(source)
    assignments = make_assignments(binary)
    saved = pd.read_csv(output / "split_assignments.local.csv", dtype={KEY: str})
    pd.testing.assert_frame_equal(assignments.reset_index(drop=True), saved.reset_index(drop=True))
    frames = {k: apply_assignments(v, assignments) for k, v in experiment_frames(binary).items()}
    for name, frame in frames.items():
        prepared = pd.read_csv(output / "prepared_datasets" / f"{name}.csv",
                               dtype={KEY: str, "_linkage_pattern": str})
        assert len(prepared) == len(frame)
        assert set(prepared[KEY]) == set(frame[KEY])
        pd.testing.assert_frame_equal(frame.reset_index(drop=True), prepared.reset_index(drop=True),
                                      check_dtype=False, atol=1e-6, rtol=1e-6)
        assert not set(frame.loc[frame.split.eq("train"), KEY]) & set(frame.loc[frame.split.eq("test"), KEY])
    nonconverged = []
    for name, record in audit["results"].items():
        frame = frames[record["cohort"]]
        test = frame.loc[frame.split.eq("test")]
        pipe = joblib.load(output / "models" / f"{name}.joblib")
        actual = youth_predictions(test, pipe.predict_proba(test[record["features"]]))
        recorded = pd.read_csv(output / f"{name}.predictions.local.csv", dtype={KEY: str})
        pd.testing.assert_frame_equal(actual.reset_index(drop=True), recorded.reset_index(drop=True),
                                      check_dtype=False, atol=1e-6, rtol=1e-6)
        scores = metrics(actual)
        for field in ("accuracy", "macro_f1", "roc_auc_negative", "log_loss", "brier_negative"):
            assert np.isclose(scores[field], record["test"][field], atol=1e-6), (name, field)
        assert len(record["cv_candidates"]) == (3 if record["algorithm"] == "ordinal_logistic" else 4)
        assert all(len(candidate["fold_metrics"]) == 3 for candidate in record["cv_candidates"])
        if record["ordinal_converged"] is False:
            nonconverged.append(name)
    result = {"source_hash_unchanged": True, "experiments_verified": len(expected),
              "shared_split_verified": True, "saved_model_predictions_reproduced": True,
              "nonconverged_ordinal_models": nonconverged}
    (output / "verification.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "testing_evaluation/v2_run")
    verify(parser.parse_args().output)
