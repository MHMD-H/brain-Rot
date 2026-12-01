from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train_simple import one_row_per_youth, run
from final_mart_preprocessor import COLUMNS, KEY, OUTCOME


def test_simple_pipeline_keeps_every_youth_and_reports_match_coverage(tmp_path: Path):
    rows = []
    for person in range(80):
        linked = person >= 40
        for scenario in range(2 if linked else 1):
            row = {column: np.nan for column in COLUMNS}
            row.update({
                "final_mart_id": len(rows) + 1, KEY: person + 1,
                "fl579_youth_respondent_id": person + 1,
                "age_years": 18 if linked else 17,
                "country": "FR" if linked else "GB",
                "gender_group": "female" if linked else "male",
                "youth_social_media_hours": 8 if linked else 1,
                "parent_avg_perceived_impact_ordinal": 4 if linked else 2,
                "ukhls_avg_loneliness_score": 2 if linked else 1,
                "mendeley_avg_crt_score": scenario + 1 if linked else np.nan,
                "mendeley_avg_rspan_score": scenario + 2 if linked else np.nan,
                "mendeley_matched": int(linked),
                "interruption_matched": int(linked),
                OUTCOME: 3,
            })
            rows.append(row)
    frame = pd.DataFrame(rows, columns=COLUMNS)
    youth = one_row_per_youth(frame)
    assert len(youth) == 80
    assert youth.loc[youth[KEY] == 41, "mendeley_avg_crt_score"].iloc[0] == 1.5

    path = tmp_path / "mart.csv"
    frame.to_csv(path, index=False)
    report = run(path, tmp_path / "out", k_values=[2])
    assert report["distinct_youth"] == 80
    assert report["linked_youth"] == report["unlinked_youth"] == 40
    assert sum(item["youths"] for item in report["clusters"]) == 80
    assert sum(item["linked"] for item in report["clusters"]) == 40
    assert 0 <= report["test_silhouette"] <= 1
