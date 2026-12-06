"""Training-fold-only imputation, encoding, and scaling."""

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, TargetEncoder

if __package__:
    from .config import SEED, YOUTH_NOMINAL
else:
    from config import SEED, YOUTH_NOMINAL


def numeric_distribution(train, columns):
    """Audit the training partition only; use median for skew/outliers."""
    result = {}
    for col in columns:
        values = train[col].dropna().astype(float)
        if values.empty:
            raise ValueError(f"No observed training values for {col}")
        q1, q3 = values.quantile([.25, .75])
        iqr = q3 - q1
        outliers = int(((values < q1 - 1.5 * iqr) | (values > q3 + 1.5 * iqr)).sum()) if iqr else 0
        skew = float(values.skew()) if len(values) >= 3 else 0.0
        strategy = "median" if outliers or (np.isfinite(skew) and abs(skew) > 1) else "mean"
        result[col] = {
            "observed": int(len(values)),
            "missing": int(train[col].isna().sum()),
            "min": float(values.min()),
            "median": float(values.median()),
            "max": float(values.max()),
            "skew": skew if np.isfinite(skew) else None,
            "iqr_outliers": outliers,
            "imputation": strategy,
        }
    return result


def make_preprocessor(numeric_audit, scale, nominal_cols=YOUTH_NOMINAL):
    transforms = []
    for col, info in numeric_audit.items():
        steps = [("impute", SimpleImputer(strategy=info["imputation"], keep_empty_features=True))]
        if scale:
            steps.append(("scale", StandardScaler()))
        transforms.append((col, Pipeline(steps), [col]))
    transforms.append((
        "nominal",
        Pipeline([
            ("impute", SimpleImputer(strategy="constant", fill_value="Unknown")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]),
        list(nominal_cols),
    ))
    return ColumnTransformer(transforms, sparse_threshold=0)


def make_enriched_preprocessor(num_cols, ohe_cat_cols, te_cat_cols, seed=SEED, te_folds=5):
    """Build leakage-safe preprocessor with fold-internal TargetEncoder and OHE."""
    te_cv = StratifiedKFold(n_splits=max(2, int(te_folds)), shuffle=True, random_state=seed)
    transforms = [
        (
            "num",
            Pipeline([
                ("impute", SimpleImputer(strategy="median", keep_empty_features=True)),
                ("scale", StandardScaler()),
            ]),
            list(num_cols),
        ),
        (
            "cat_ohe",
            Pipeline([
                ("impute", SimpleImputer(strategy="constant", fill_value="Missing")),
                ("onehot", OneHotEncoder(handle_unknown="ignore", min_frequency=15, sparse_output=False)),
            ]),
            list(ohe_cat_cols),
        ),
    ]
    if te_cat_cols:
        transforms.append((
            "cat_te",
            Pipeline([
                ("impute", SimpleImputer(strategy="constant", fill_value="UNK")),
                ("target", TargetEncoder(cv=te_cv)),
            ]),
            list(te_cat_cols),
        ))
    return ColumnTransformer(transforms, sparse_threshold=0)


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path
    from config import BASELINE, INTEGRATED, KEY, TARGET, TEST_FRACTION
    from data import FinalMartData
    from sklearn.model_selection import train_test_split

    parser = argparse.ArgumentParser(description="Audit training-only preprocessing choices")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "output")
    args = parser.parse_args()
    data = FinalMartData(args.input)
    eligible, _ = data.select_features(data.aggregate_youth(data.select_cohort(data.load())[0])[0])
    train, test = train_test_split(
        eligible, test_size=TEST_FRACTION, random_state=SEED, stratify=eligible[TARGET]
    )
    result = {
        "train_youth": len(train),
        "test_youth": len(test),
        "disjoint_youth": not bool(set(train[KEY]) & set(test[KEY])),
        "numeric_training_audit": numeric_distribution(train, [c for c in INTEGRATED if c not in YOUTH_NOMINAL]),
        "baseline_features": BASELINE,
        "integrated_features": INTEGRATED,
        "note": "This script audits training data only. Imputers and encoders are fitted separately inside training.py CV folds.",
    }
    destination = args.output / "preprocessing_audit.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Training-only preprocessing audit: {destination}")
