"""Checks that protect aggregation meaning, shared identities, and fold isolation."""
import sys
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from config import KEY
from preprocessing.aggregation import aggregate_youth, experiment_frames
from preprocessing.cohort import binary_cohort
from preprocessing.selection import select_one_scenario
from preprocessing.splitting import make_assignments, apply_assignments
from preprocessing.pipeline import prepare_features
from preprocessing.feature_sets import FEATURE_SETS
from preprocessing.validation import load_v2
from preprocessing.schema import DEFAULT_INPUT, EXTRA_HOURS
from testing_evaluation.v2_evaluation import youth_predictions


@pytest.fixture(scope="module")
def source():
    if not DEFAULT_INPUT.exists():
        pytest.skip("Local private V2 export unavailable")
    return load_v2()[1]


def test_mean_counts_distinct_crt_units_not_task_multiplicity():
    frame = pd.DataFrame({KEY: ["a"] * 3, "crt_performance_group": ["low", "low", "high"],
                          "interruption_task_code": ["x", "y", "x"],
                          "mendeley_avg_crt_score": [0., 0., 2.],
                          "mendeley_avg_rspan_score": [2., 2., 4.],
                          "interruption_avg_post_rt_seconds": [1., 3., 5.],
                          "interruption_avg_accuracy_delta": [0., 1., 2.],
                          "country": ["A"] * 3})
    result = aggregate_youth(frame)
    assert result.mendeley_avg_crt_score.iloc[0] == 1.
    assert result.interruption_avg_post_rt_seconds.iloc[0] == 3.
    frame.loc[1, "country"] = "B"
    with pytest.raises(ValueError, match="Conflicting stable"):
        aggregate_youth(frame)


def test_all_experiments_share_split_membership(source):
    binary = binary_cohort(source)
    assignments = make_assignments(binary)
    identity = assignments.set_index(KEY)["split"]
    frames = experiment_frames(binary)
    for name, frame in frames.items():
        data = apply_assignments(frame, assignments)
        assert not set(data.loc[data.split.eq("train"), KEY]) & set(data.loc[data.split.eq("test"), KEY])
        assert data["split"].equals(data[KEY].map(identity))
        assert data.groupby(KEY).cv_fold.nunique().eq(1).all()
        if name != "all_scenarios":
            assert not data[KEY].duplicated().any()
    assert set(frames["all_youth"][KEY]) == set(frames["all_scenarios"][KEY])
    assert set(frames["all_youth_single_scenario"][KEY]) == set(frames["all_scenarios"][KEY])
    assert len(frames) == 3


def test_single_scenario_is_original_row_and_stable_under_reordering(source):
    binary = binary_cohort(source)
    selected = select_one_scenario(binary)
    pd.testing.assert_frame_equal(selected, select_one_scenario(binary.sample(frac=1, random_state=7)))
    assert selected[KEY].is_unique and len(selected) == binary[KEY].nunique()
    originals = binary.set_index("final_mart_id").loc[selected.final_mart_id].reset_index()
    pd.testing.assert_frame_equal(selected[binary.columns], originals[binary.columns], check_dtype=False)
    changed = binary.copy()
    changed["fl579_youth_mart_id"] += 100000
    changed["final_mart_id"] += 200000
    changed["_binary_target"] = 3 - changed["_binary_target"]
    changed["youth_perceived_impact_ordinal"] = 6 - changed["youth_perceived_impact_ordinal"]
    changed["youth_social_media_hours"] = 24 - changed["youth_social_media_hours"]
    chosen_again = select_one_scenario(changed)
    units = [KEY, "crt_performance_group", "interruption_task_code"]
    pd.testing.assert_frame_equal(selected[units], chosen_again[units])


def test_split_preserves_saved_current_assignments(source):
    path = ROOT / "testing_evaluation/v2_run/split_assignments.local.csv"
    if not path.exists():
        pytest.skip("Private current assignments unavailable")
    saved = pd.read_csv(path, dtype={KEY: str})
    assigned = make_assignments(binary_cohort(source))
    pd.testing.assert_frame_equal(assigned.reset_index(drop=True), saved.reset_index(drop=True))


def test_current_numeric_policy_and_ordinal_only_scaling(source):
    train = source.loc[source.mendeley_matched.eq(1)].head(500)
    features = FEATURE_SETS["integrated"]
    numeric = [c for c in features if c not in {"country", "gender_group", "youth_perceived_social_time_code", "youth_primary_social_reason_code"} and not c.endswith("_selected")]
    for algorithm in ("ordinal_logistic", "catboost"):
        prep = prepare_features(train, features, algorithm)
        matrix = prep.fit_transform(train)
        assert np.isfinite(matrix).all()
        for col in numeric:
            pipe = prep.named_transformers_[col]
            assert pipe.named_steps["impute"].statistics_[0] == pytest.approx(train[col].median())
            assert ("scale" in pipe.named_steps) == (algorithm == "ordinal_logistic")
            assert ("spline" in pipe.named_steps) == (algorithm == "ordinal_logistic" and col == "youth_social_media_hours")


def test_youth_aggregation_rejects_conflicting_target(source):
    rows = source.head(2).copy()
    rows.iloc[1, rows.columns.get_loc(KEY)] = rows.iloc[0][KEY]
    rows.iloc[1, rows.columns.get_loc("youth_perceived_impact_ordinal")] = 5 if rows.iloc[0].youth_perceived_impact_ordinal != 5 else 1
    with pytest.raises(ValueError, match="Conflicting stable"):
        aggregate_youth(rows)


def test_median_is_fitted_on_train_and_empty_feature_stays_local():
    col = EXTRA_HOURS[0]
    train = pd.DataFrame({"youth_social_media_hours": [1., 3., np.nan],
                          "country": ["A"] * 3, "gender_group": ["male"] * 3,
                          col: [np.nan] * 3})
    prep = prepare_features(train, ("youth_social_media_hours", "country", "gender_group", col), "xgboost")
    prep.fit(train)
    test = train.iloc[[0]].copy()
    test["youth_social_media_hours"] = np.nan
    test[col] = np.nan
    transformed = prep.transform(test)
    assert transformed[0, 0] == 2.
    assert transformed[0, 1] == 0.


def test_probability_mean_counts_each_youth_once():
    rows = pd.DataFrame({KEY: ["a", "a", "b"], "_binary_target": [1, 1, 2]})
    pred = youth_predictions(rows, np.array([[.8, .2], [.4, .6], [.1, .9]]))
    assert len(pred) == 2
    assert pred.predicted.tolist() == [1, 2]
    assert pred.p_positive.iloc[0] == pytest.approx(.6)
