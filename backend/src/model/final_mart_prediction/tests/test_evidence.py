"""Paired comparisons must preserve respondent alignment and estimate real differences."""
import sys
from pathlib import Path
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import KEY
from testing_evaluation.deliverables import paired_accuracy_difference


def test_paired_interval_is_deterministic_and_uses_same_youths():
    left = pd.DataFrame({KEY: ["a", "b", "c"], "actual": [1, 2, 1], "predicted": [1, 1, 1]})
    right = left.copy(); right["predicted"] = right["actual"]
    result = paired_accuracy_difference(left, right, repeats=100)
    assert result == paired_accuracy_difference(left, right, repeats=100)
    assert result["difference_pp"] == pytest.approx(100 / 3)
    with pytest.raises(ValueError, match="same youth"):
        paired_accuracy_difference(left, right.iloc[::-1].reset_index(drop=True), repeats=10)
