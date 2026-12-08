"""Targeted checks for the two source answers and five-class preprocessing."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data import FinalMartData
from ordinal import OrdinalLogistic
from preprocessing import make_preprocessor, numeric_distribution
from priority1.config import MART_COLUMNS, NEW_FIELDS, THREE_CLASS_MAP, THREE_CLASS_NAMES
from priority1.train import bootstrap_difference


def test_source_codes_and_stable_youth(tmp_path):
    row = dict.fromkeys(MART_COLUMNS)
    row.update({"final_mart_id": 1, "fl579_youth_mart_id": 9,
                "fl579_youth_respondent_id": "y1", "age_years": 18,
                "country": "AT", "gender_group": "female", "youth_social_media_hours": 2,
                "youth_perceived_impact_ordinal": 3,
                "youth_perceived_social_time_code": 1,
                "youth_primary_social_reason_code": 9,
                "parent_matched": 1, "ukhls_matched": 1,
                "mendeley_matched": 1, "interruption_matched": 1})
    path = tmp_path / "mart.csv"
    pd.DataFrame([row], columns=MART_COLUMNS).to_csv(path, index=False)
    loaded = FinalMartData(path, columns=MART_COLUMNS).load()
    assert loaded.iloc[0]["youth_primary_social_reason_code"] == 9
    pd.DataFrame([{**row, "youth_primary_social_reason_code": 10}], columns=MART_COLUMNS).to_csv(path, index=False)
    with pytest.raises(ValueError, match="Invalid source answer"):
        FinalMartData(path, columns=MART_COLUMNS).load()


def test_nominal_answers_and_spline_in_training_pipeline():
    train = pd.DataFrame({"youth_social_media_hours": [0, 1, 2, 4, 6, 8, 12, 14],
                          "country": ["AT"] * 8, "gender_group": ["female"] * 8,
                          NEW_FIELDS[0]: [1, 1, 2, 3, 3, np.nan, 2, 1],
                          NEW_FIELDS[1]: [1, 2, 3, 4, 5, 6, 7, np.nan]})
    prep = make_preprocessor(numeric_distribution(train, ["youth_social_media_hours"]),
                             scale=True, nominal_questions=NEW_FIELDS,
                             spline_columns=("youth_social_media_hours",))
    result = prep.fit_transform(train)
    assert np.isfinite(result).all()
    assert "survey_answers__youth_primary_social_reason_code_7.0" in prep.get_feature_names_out()


def test_ordinal_logistic_five_classes():
    x = np.arange(40, dtype=float).reshape(-1, 1)
    y = np.tile(np.arange(1, 6), 8)
    model = OrdinalLogistic(n_classes=5, max_iter=200).fit(x, y)
    probabilities = model.predict_proba(x[:3])
    assert probabilities.shape == (3, 5)
    assert np.allclose(probabilities.sum(axis=1), 1)


def test_three_class_mapping_keeps_neutral_and_order():
    raw = pd.Series([1, 2, 3, 4, 5])
    assert raw.map(THREE_CLASS_MAP).tolist() == [1, 1, 2, 3, 3]
    assert list(THREE_CLASS_NAMES.values()) == ["positive", "neutral", "negative"]
    # The comparison metric must use exactly three, rather than five, classes.
    actual = np.array([1, 2, 3, 3])
    base = np.array([1, 1, 3, 3])
    improved = np.array([1, 2, 3, 3])
    comparison = bootstrap_difference(actual, base, improved, (1, 2, 3), repeats=50)
    assert comparison["macro_f1_delta"] > 0
