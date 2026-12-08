"""Scenario probabilities are combined once per independent FL579 youth."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.optimize import approx_fprime

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from priority2.train_repeated import youth_predictions
from ordinal import _loss_gradient
from priority2.train_binary import BINARY_MAP


def test_repeated_scenarios_average_probabilities_and_keep_original_q7():
    rows = pd.DataFrame({"fl579_youth_respondent_id": ["b", "a", "a"],
                         "youth_perceived_impact_ordinal": [3, 4, 4]})
    probs = np.array([[.1, .8, .1], [.1, .2, .7], [.2, .6, .2]])
    ids, truth, predicted = youth_predictions(rows, probs)
    assert ids == ["a", "b"]
    assert truth.tolist() == [3, 2]
    assert predicted.tolist() == [3, 2]
    rows.loc[2, "youth_perceived_impact_ordinal"] = 5
    with pytest.raises(ValueError, match="Conflicting target"):
        youth_predictions(rows, probs)


def test_binary_target_excludes_neutral_and_averages_two_classes():
    assert pd.Series([1, 2, 3, 4, 5]).map(BINARY_MAP).tolist()[:2] == [1, 1]
    assert pd.isna(pd.Series([3]).map(BINARY_MAP).iat[0])
    assert pd.Series([4, 5]).map(BINARY_MAP).tolist() == [2, 2]
    rows = pd.DataFrame({"fl579_youth_respondent_id": ["x", "x", "y"],
                         "youth_perceived_impact_ordinal": [1, 1, 5]})
    ids, actual, predicted = youth_predictions(rows, np.array([[.8, .2], [.4, .6], [.1, .9]]), BINARY_MAP)
    assert ids == ["x", "y"]
    assert actual.tolist() == [1, 2]
    assert predicted.tolist() == [1, 2]


@pytest.mark.parametrize("classes", [2, 3, 5])
def test_ordinal_gradient_matches_finite_difference(classes):
    rng = np.random.default_rng(42)
    x = rng.normal(size=(35, 4))
    y = np.tile(np.arange(1, classes + 1), 35 // classes + 1)[:35]
    params = np.r_[rng.normal(scale=.1, size=4), -.5,
                   np.full(classes - 2, -.2)]
    actual = _loss_gradient(params, x, y, 1.0)[1]
    finite = approx_fprime(params, lambda z: _loss_gradient(z, x, y, 1.0)[0], 1e-7)
    np.testing.assert_allclose(actual, finite, rtol=2e-4, atol=1e-5)
