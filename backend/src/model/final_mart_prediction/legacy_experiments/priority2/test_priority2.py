"""Check source selection coding and final-mart youth consistency."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data import FinalMartData
from priority1.config import MART_COLUMNS as PRIOR_COLUMNS
from priority2.config import MART_COLUMNS, SECOND_FIELDS
from priority2.prepare_local_export import build


def test_multi_select_mapping_and_invalid_source_answer(tmp_path):
    prior = pd.DataFrame([{c: None for c in PRIOR_COLUMNS}])
    prior.loc[0, ["final_mart_id", "fl579_youth_mart_id", "fl579_youth_respondent_id",
                  "age_years", "youth_social_media_hours", "youth_perceived_impact_ordinal",
                  "parent_matched", "ukhls_matched", "mendeley_matched", "interruption_matched"]] = [1, 1, "1", 17, 2, 3, 1, 1, 1, 1]
    prior_path = tmp_path / "prior.csv"
    prior.to_csv(prior_path, index=False)
    youth = pd.DataFrame([{c.replace("youth_", "").replace("_selected", ""): "Not Selected"
                           for c in SECOND_FIELDS}])
    youth.insert(0, "uniqid", "1")
    youth.loc[0, "q10_13"] = "Selected"
    youth_path = tmp_path / "source.csv"
    youth.to_csv(youth_path, index=False)
    output = tmp_path / "extended.csv"
    build(prior_path, youth_path, output)
    loaded = FinalMartData(output, columns=MART_COLUMNS).load()
    assert loaded.at[0, "youth_q10_13_selected"] == 1
    assert loaded.at[0, "youth_q6b_1_selected"] == 0
    youth.loc[0, "q10_13"] = "Unknown"
    youth.to_csv(youth_path, index=False)
    with pytest.raises(ValueError, match="Unknown answer"):
        build(prior_path, youth_path, output)


def test_invalid_indicator_rejected(tmp_path):
    row = {c: None for c in MART_COLUMNS}
    row.update({"final_mart_id": 1, "fl579_youth_mart_id": 1,
                "fl579_youth_respondent_id": "1", "age_years": 17,
                "youth_social_media_hours": 2, "youth_q10_2_selected": 9,
                "parent_matched": 1, "ukhls_matched": 1,
                "mendeley_matched": 1, "interruption_matched": 1})
    path = tmp_path / "invalid.csv"
    pd.DataFrame([row], columns=MART_COLUMNS).to_csv(path, index=False)
    with pytest.raises(ValueError, match="Invalid multi-select indicator"):
        FinalMartData(path, columns=MART_COLUMNS).load()
