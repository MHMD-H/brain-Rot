"""Frozen held-out predictions and aggregate metrics."""

import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, mean_absolute_error


def evaluate(model, X, y):
    predicted = np.asarray(model.predict(X)).reshape(-1)
    classes = [1, 2, 3, 4, 5]
    return {"class_support": {str(k): int((y == k).sum()) for k in classes},
            "per_class": classification_report(y, predicted, labels=classes,
                                                output_dict=True, zero_division=0),
            "accuracy": float(accuracy_score(y, predicted)),
            "correct_predictions": int(np.sum(np.asarray(y) == predicted)),
            "evaluated_youth": int(len(y)),
            "macro_f1": float(f1_score(y, predicted, labels=classes, average="macro", zero_division=0)),
            "mae_ordered_codes": float(mean_absolute_error(y, predicted)),
            "confusion_matrix": confusion_matrix(y, predicted, labels=classes).tolist()}


def paired_bootstrap(y, base_predictions, integrated_predictions, seed, repeats=1000):
    """Paired percentile interval; descriptive uncertainty on the fixed test cohort."""
    rng = np.random.default_rng(seed)
    n = len(y)
    differences = []
    for _ in range(repeats):
        idx = rng.integers(0, n, n)
        differences.append(f1_score(y[idx], integrated_predictions[idx], labels=[1,2,3,4,5],
                                    average="macro", zero_division=0) -
                           f1_score(y[idx], base_predictions[idx], labels=[1,2,3,4,5],
                                    average="macro", zero_division=0))
    return {"macro_f1_difference": float(f1_score(y, integrated_predictions, labels=[1,2,3,4,5], average="macro") -
                                         f1_score(y, base_predictions, labels=[1,2,3,4,5], average="macro")),
            "paired_bootstrap_95pct": [float(v) for v in np.quantile(differences, [.025, .975])],
            "bootstrap_repeats": repeats}


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path
    import joblib
    from data import FinalMartData
    from config import KEY, TARGET

    parser = argparse.ArgumentParser(description="Re-evaluate locally saved frozen models")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "output")
    args = parser.parse_args()
    prior = json.loads((args.output / "report.json").read_text(encoding="utf-8"))
    split = json.loads((args.output / "split_ids.local.json").read_text(encoding="utf-8"))
    data = FinalMartData(args.input)
    source = data.load()
    if data.audit(source)["input_sha256"] != prior["input_audit"]["input_sha256"]:
        raise ValueError("Input fingerprint differs from the training report")
    eligible, _ = data.select_features(data.aggregate_youth(data.select_cohort(source)[0])[0])
    ids = set(split["test_youth"])
    test = eligible.loc[eligible[KEY].astype(str).isin(ids)].copy()
    if len(test) != len(ids):
        raise ValueError("Saved test IDs do not match eligible youths")
    y = test[TARGET].astype(int).to_numpy()
    results = {}
    for name, previous in prior["experiments"].items():
        model = joblib.load(args.output / f"{name}.local.joblib")
        results[name] = evaluate(model, test[list(previous["features"])], y)
    destination = args.output / "evaluation_check.json"
    destination.write_text(json.dumps({"input_sha256": prior["input_audit"]["input_sha256"],
                                       "test_youth": len(test), "models": results}, indent=2), encoding="utf-8")
    print(f"Re-evaluated {len(results)} frozen models on {len(test)} youths. Report: {destination}")
