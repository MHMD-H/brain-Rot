"""Training-fitted numeric scaling and categorical encoding."""

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .config import CATEGORICAL, SOURCE_BLOCKS


def make_balanced_pipeline(blocks=SOURCE_BLOCKS):
    """Scale numeric source blocks and lightly weight one-hot context."""
    transforms = []
    weights = {}
    for source, columns in blocks.items():
        transforms.append((source, Pipeline([
            ("median", SimpleImputer(strategy="median", keep_empty_features=True)),
            ("scale", StandardScaler()),
        ]), columns))
        weights[source] = 1 / np.sqrt(len(columns))
    transforms.append(("categories", Pipeline([
        ("missing", SimpleImputer(strategy="constant", fill_value="Unknown")),
        ("one_hot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ]), CATEGORICAL))
    weights["categories"] = .5
    return ColumnTransformer(transforms, transformer_weights=weights)
