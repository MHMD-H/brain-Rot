from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.preprocessing import OneHotEncoder

from final_mart_preprocessor import COLUMNS, FinalMartPreprocessor, KEY, OUTCOME


def sample_csv(tmp_path: Path):
    rows = []
    for person, hours in enumerate((0.0, 1.0, 2.0, np.nan), start=1):
        row = {column: np.nan for column in COLUMNS}
        row.update({"final_mart_id": person, KEY: person, "age_years": 16 + person % 3,
                    "youth_social_media_hours": hours, "country": "EG" if person % 2 else "GB",
                    "gender_group": "female" if person % 2 else "male",
                    OUTCOME: np.nan if person == 2 else 4})
        rows.append(row)
    duplicate = rows[0].copy()
    duplicate["final_mart_id"] = 5
    rows.append(duplicate)
    path = tmp_path / "mart.csv"
    pd.DataFrame(rows, columns=COLUMNS).to_csv(path, index=False, header=False)
    return path


def test_full_cohort_one_hot_and_q7_separation(tmp_path):
    processor = FinalMartPreprocessor(sample_csv(tmp_path))
    features, context = processor.prepare(
        ["age_years", "youth_social_media_hours"], ["gender_group", "country"]
    )
    assert processor.report["source_rows"] == 5
    assert len(features) == len(context) == 4
    assert context[OUTCOME].isna().sum() == 1
    assert OUTCOME not in features.columns
    assert not any("mart_id" in name for name in features.columns)
    assert not features.isna().any().any()
    assert features["number__youth_social_media_hours"].between(0, 1).all()
    assert isinstance(processor.pipeline.named_transformers_["category"].named_steps["one_hot"], OneHotEncoder)
    assert any("country_EG" in name for name in features.columns)


def test_outcome_and_unmatched_sources_are_not_features(tmp_path):
    processor = FinalMartPreprocessor(sample_csv(tmp_path))
    with pytest.raises(ValueError, match="IDs, Q7"):
        processor.prepare([OUTCOME], [])
    with pytest.raises(ValueError, match="unmatched source summaries"):
        processor.prepare(["ukhls_avg_loneliness_score"], [])
