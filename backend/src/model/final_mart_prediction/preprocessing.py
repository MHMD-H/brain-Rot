"""Training-fold-only imputation and encoding."""

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, SplineTransformer, StandardScaler

if __package__:
    from .config import YOUTH_NOMINAL
else:
    from config import YOUTH_NOMINAL


def numeric_distribution(train, columns):
    """Audit the training partition only; use median for skew/outliers."""
    result = {}
    for col in columns:
        values = train[col].dropna().astype(float)
        if values.empty:
            raise ValueError(f"No observed training values for {col}")
        q1, q3 = values.quantile([.25, .75])
        iqr = q3 - q1
        outliers = int(((values < q1 - 1.5*iqr) | (values > q3 + 1.5*iqr)).sum()) if iqr else 0
        skew = float(values.skew()) if len(values) >= 3 else 0.0
        strategy = "median" if outliers or (np.isfinite(skew) and abs(skew) > 1) else "mean"
        result[col] = {"observed": int(len(values)), "missing": int(train[col].isna().sum()),
                       "min": float(values.min()), "median": float(values.median()),
                       "max": float(values.max()), "skew": skew if np.isfinite(skew) else None,
                       "iqr_outliers": outliers, "imputation": strategy}
    return result


def make_preprocessor(numeric_audit, scale, nominal_questions=(), spline_columns=()):
    transforms = []
    for col, info in numeric_audit.items():
        steps = [("impute", SimpleImputer(strategy=info["imputation"], keep_empty_features=True))]
        if col in spline_columns:
            steps.append(("spline", SplineTransformer(n_knots=4, degree=3, include_bias=False,
                                                        extrapolation="constant")))
        if scale:
            steps.append(("scale", StandardScaler()))
        transforms.append((col, Pipeline(steps), [col]))
    transforms.append(("nominal", Pipeline([
        ("impute", SimpleImputer(strategy="constant", fill_value="Unknown")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ]), list(YOUTH_NOMINAL)))
    if nominal_questions:
        transforms.append(("survey_answers", Pipeline([
            # Preserve unknown/inapplicable responses as their own category.
            ("impute", SimpleImputer(strategy="constant", fill_value=-1)),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]), list(nominal_questions)))
    return ColumnTransformer(transforms, sparse_threshold=0)


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path
    from config import BASELINE, INTEGRATED, KEY, TARGET, MODEL_TARGET, TARGET_MAP, SEED, TEST_FRACTION
    from data import FinalMartData
    from sklearn.model_selection import train_test_split

    parser = argparse.ArgumentParser(description="Audit training-only preprocessing choices")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "output_three_class")
    args = parser.parse_args()
    data = FinalMartData(args.input)
    eligible, _ = data.select_features(data.aggregate_youth(data.select_cohort(data.load())[0])[0])
    eligible[MODEL_TARGET] = eligible[TARGET].map(TARGET_MAP).astype(int)
    train, test = train_test_split(eligible, test_size=TEST_FRACTION, random_state=SEED, stratify=eligible[MODEL_TARGET])
    result = {"train_youth": len(train), "test_youth": len(test),
              "disjoint_youth": not bool(set(train[KEY]) & set(test[KEY])),
              "numeric_training_audit": numeric_distribution(train, [c for c in INTEGRATED if c not in YOUTH_NOMINAL]),
              "baseline_features": BASELINE, "integrated_features": INTEGRATED,
              "note": "This script audits training data only. Imputers and encoders are fitted separately inside training.py CV folds."}
    destination = args.output / "preprocessing_audit.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Training-only preprocessing audit: {destination}")
