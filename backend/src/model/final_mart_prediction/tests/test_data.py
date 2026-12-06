import pandas as pd
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import COLUMNS, KEY, TARGET, MODEL_TARGET, TARGET_MAP
from data import FinalMartData
from training import split_youth
from preprocessing import numeric_distribution, make_preprocessor


def scenario(**changes):
    row = dict.fromkeys(COLUMNS)
    row.update({KEY: "a", "fl579_youth_mart_id": 1, "age_years": 18,
                "country": "A", "gender_group": "female", "youth_social_media_hours": 2,
                TARGET: 3, "parent_matched": 1, "ukhls_matched": 1,
                "mendeley_matched": 1, "interruption_matched": 1,
                "crt_performance_group": "low", "mendeley_avg_crt_score": 1,
                "mendeley_avg_rspan_score": .2, "interruption_task_code": "x",
                "interruption_avg_post_rt_seconds": .4, "interruption_avg_accuracy_delta": -.1})
    row.update(changes)
    return row


def test_aggregation_equal_weights_distinct_scenarios(tmp_path):
    rows = [scenario(), scenario(interruption_task_code="y", interruption_avg_post_rt_seconds=.8),
            scenario(crt_performance_group="high", mendeley_avg_crt_score=3,
                     interruption_avg_post_rt_seconds=.8),
            scenario(crt_performance_group="high", mendeley_avg_crt_score=3,
                     interruption_task_code="y", interruption_avg_post_rt_seconds=1.2)]
    youth, detail = FinalMartData(tmp_path / "input.csv").aggregate_youth(pd.DataFrame(rows))
    assert len(youth) == 1 and detail["multi_scenario_youth"] == 1
    assert youth.iloc[0]["mendeley_avg_crt_score"] == 2
    assert youth.iloc[0]["interruption_avg_post_rt_seconds"] == pytest.approx(.8)
    assert "interruption_task_code" not in youth


def test_aggregation_rejects_conflicting_q7(tmp_path):
    rows = pd.DataFrame([scenario(), scenario(**{TARGET: 4})])
    with pytest.raises(ValueError, match="stable"):
        FinalMartData(tmp_path / "input.csv").aggregate_youth(rows)


def test_all_youth_cohort_keeps_unmatched_people(tmp_path):
    rows = pd.DataFrame([scenario(**{KEY: "matched"}),
                         scenario(**{KEY: "unmatched", "mendeley_matched": 0})])
    data = FinalMartData(tmp_path / "input.csv")
    selected, _ = data.select_cohort(rows, fully_matched=False)
    matched, _ = data.select_cohort(rows)
    assert set(selected[KEY]) == {"matched", "unmatched"}
    assert set(matched[KEY]) == {"matched"}


def test_split_and_training_only_imputation():
    rows = pd.DataFrame([scenario(**{KEY: f"y{i}", TARGET: i % 5 + 1,
                                     "youth_social_media_hours": float(i)}) for i in range(50)])
    rows[MODEL_TARGET] = rows[TARGET].map(TARGET_MAP).astype(int)
    assert rows.groupby(TARGET)[MODEL_TARGET].first().to_dict() == TARGET_MAP
    train, test = split_youth(rows)
    assert not set(train[KEY]) & set(test[KEY])
    audit = numeric_distribution(train, ["youth_social_media_hours"])
    transformer = make_preprocessor(audit, scale=True)
    transformer.fit(train[["youth_social_media_hours", "country", "gender_group"]])
    fitted = transformer.named_transformers_["youth_social_media_hours"].named_steps["impute"]
    expected = train["youth_social_media_hours"].median() if audit["youth_social_media_hours"]["imputation"] == "median" else train["youth_social_media_hours"].mean()
    assert fitted.statistics_[0] == pytest.approx(expected)
    assert len(transformer.transform(test[["youth_social_media_hours", "country", "gender_group"]])) == len(test)


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
