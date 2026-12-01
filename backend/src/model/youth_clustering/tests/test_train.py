import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "comparisons"))
from train_matched import FEATURES, one_row_per_youth, run
from final_mart_preprocessor import COLUMNS, KEY, OUTCOME


def test_grid_uses_all_match_rows_and_keeps_respondents_in_one_split(tmp_path: Path):
    rows = []
    for person in range(180):
        row = {column: np.nan for column in COLUMNS}
        row.update({
            KEY: person + 1,
            "fl579_youth_respondent_id": person + 1,
            "age_years": 18,
            "gender_group": "female" if person % 2 else "male",
            "country": "GB" if person % 3 else "FR",
            "youth_social_media_hours": (person % 20) / 2,
            "social_hours_band_start": (person % 20) // 2,
            "parent_avg_total_screen_hours": 2 + person % 5,
            "parent_avg_perceived_impact_ordinal": 1 + person % 5,
            "ukhls_avg_loneliness_score": 1 + (person % 3) / 2,
            "ukhls_avg_ghq_caseness_score": person % 4,
            "mendeley_avg_crt_score": person % 4,
            "mendeley_avg_rspan_score": 5 + person % 10,
            "interruption_avg_post_rt_seconds": .4 + (person % 10) / 10,
            "interruption_avg_accuracy_delta": (person % 5) / 20,
            "crt_performance_group": "low" if person % 2 else "high",
            "parent_matched": 1, "ukhls_matched": 1,
            "mendeley_matched": 1, "interruption_matched": 1,
            OUTCOME: (person % 5) + 1,
        })
        for task in ("LD", "PM"):
            matched = row.copy()
            matched["final_mart_id"] = len(rows) + 1
            matched["interruption_task_code"] = task
            matched["interruption_avg_post_rt_seconds"] += .1 if task == "PM" else 0
            rows.append(matched)
        if person < 30:
            unmatched = row.copy()
            unmatched["final_mart_id"] = len(rows) + 1
            unmatched["mendeley_matched"] = 0
            unmatched["interruption_matched"] = 0
            rows.append(unmatched)
    csv = tmp_path / "final-mart.csv"
    output = tmp_path / "out"
    pd.DataFrame(rows, columns=COLUMNS).to_csv(csv, index=False, header=False)

    result = run(csv, output, k_values=[2, 3])
    assert result["source_rows"] == 390
    assert result["matched_rows"] == 360
    assert result["excluded_unmatched_rows"] == 30
    assert result["distinct_youth"] == 180
    assert result["train_rows"] + result["test_rows"] == 360
    assert result["train_respondents"] + result["test_respondents"] == 180
    assert result["selected_k"] in (2, 3)
    assert sum(c["size"] for c in result["clusters"]) == 360
    assert all(sum(c["q7_counts"].values()) == c["distinct_youth"] for c in result["clusters"])
    assert len(FEATURES) == 7
    assert result["selected_variant"] == "chosen_seven"
    assert len(result["variant_comparison"]) == 1
    assert OUTCOME not in result["feature_columns"]
    assert KEY not in result["feature_columns"]
    assert "youth_social_media_hours" in result["feature_columns"]
    assert "mendeley_avg_crt_score" in result["feature_columns"]
    assert "country" in result["feature_columns"]
    assert "gender_group" in result["feature_columns"]
    assert "interruption_avg_accuracy_delta" not in result["feature_columns"]
    model = joblib.load(output / "youth_kmeans_pipeline.joblib")
    assert model.named_steps["kmeans"].n_clusters == result["selected_k"]
    scaler = model.named_steps["preprocess"].named_transformers_["youth"].named_steps["scale"]
    assert scaler.n_samples_seen_ == result["train_rows"]
    assert json.loads((output / "cluster_summary.json").read_text(encoding="utf-8"))["selected_k"] == result["selected_k"]

    matched = pd.DataFrame(rows, columns=COLUMNS).loc[lambda frame: frame["mendeley_matched"] == 1]
    unique = one_row_per_youth(matched)
    assert len(unique) == 180
    first = unique.loc[unique[KEY] == 1].iloc[0]
    assert first["interruption_avg_post_rt_seconds"] == .45
    assert first["interruption_task_code"] == "Multiple"

    unique_result = run(csv, tmp_path / "unique", k_values=[2, 3], unique_youth=True)
    assert unique_result["analysis_grain"] == "one_youth"
    assert unique_result["selected_variant"] == "chosen_eleven"
    assert len(unique_result["feature_columns"]) == 11
    assert "interruption_avg_accuracy_delta" in unique_result["feature_columns"]
    assert "interruption_avg_accuracy_delta" not in result["feature_columns"]
    assert unique_result["matched_source_rows"] == 360
    assert unique_result["matched_rows"] == 180
    assert unique_result["collapsed_duplicate_rows"] == 180
    assert sum(c["size"] for c in unique_result["clusters"]) == 180
    assert all(c["size"] == c["distinct_youth"] for c in unique_result["clusters"])
