"""Training-fold-only imputation, encoding and preprocessing audits."""

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, SplineTransformer, StandardScaler

from config import YOUTH_NOMINAL


def numeric_distribution(train, columns):
    """Describe numeric training-fold values and choose median imputation."""
    result = {}
    for col in columns:
        values = train[col].dropna().astype(float)
        if values.empty:
            raise ValueError(f"No observed training values for {col}")
        q1, q3 = values.quantile([.25, .75])
        iqr = q3 - q1
        outliers = int(((values < q1 - 1.5 * iqr) | (values > q3 + 1.5 * iqr)).sum()) if iqr else 0
        skew = float(values.skew()) if len(values) >= 3 else 0.0
        result[col] = {"observed": int(len(values)), "missing": int(train[col].isna().sum()),
                       "min": float(values.min()), "median": float(values.median()),
                       "max": float(values.max()), "skew": skew if np.isfinite(skew) else None,
                       "iqr_outliers": outliers,
                       "imputation": "median" if outliers or (np.isfinite(skew) and abs(skew) > 1) else "mean"}
    return result


def make_preprocessor(numeric_audit, scale=False, nominal_questions=(), spline_columns=()):
    """Build a ColumnTransformer whose statistics fit inside each CV fold."""
    transforms = []
    for col, info in numeric_audit.items():
        steps = [("impute", SimpleImputer(strategy=info["imputation"], keep_empty_features=True))]
        if col in spline_columns:
            steps.append(("spline", SplineTransformer(n_knots=4, degree=3,
                                                         include_bias=False, extrapolation="constant")))
        if scale:
            steps.append(("scale", StandardScaler()))
        transforms.append((col, Pipeline(steps), [col]))
    transforms.append(("nominal", Pipeline([
        ("impute", SimpleImputer(strategy="constant", fill_value="Unknown")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ]), list(YOUTH_NOMINAL)))
    if nominal_questions:
        transforms.append(("survey_answers", Pipeline([
            ("impute", SimpleImputer(strategy="constant", fill_value=-1)),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]), list(nominal_questions)))
    return ColumnTransformer(transforms, sparse_threshold=0)
