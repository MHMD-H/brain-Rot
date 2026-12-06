from pathlib import Path

import pandas as pd

from run_eda import report


def test_report_counts_source_people_without_treating_join_rows_as_people(tmp_path: Path):
    frames = {
        "final": pd.DataFrame({
            "final_mart_id": [1, 2], "fl579_youth_mart_id": [10, 10],
            "age_years": [18, 18], "youth_social_media_hours": [2, 2],
            "parent_matched": [1, 1], "ukhls_matched": [1, 1],
            "mendeley_matched": [1, 1], "interruption_matched": [0, 1],
        }),
        "youth": pd.DataFrame({
            "source_person_id": [101], "age_years": [18], "usage_hours": [2],
            "perceived_impact_ordinal": [4], "perceived_impact_source_answer": ["4"],
        }),
        "parent": pd.DataFrame({
            "source_person_id": [201], "age_years": [18], "screen_hours": [4],
            "child_perceived_impact_ordinal": [3],
        }),
        "ukhls": pd.DataFrame({
            "source_person_id": [301], "wave_number": [15], "age_years": [18],
            "gender_group": ["female"], "loneliness_score": [2], "ghq_caseness_score": [1],
        }),
        "mendeley": pd.DataFrame({
            "source_person_id": [401], "age_years": [18], "usage_hours": [2],
            "cognitive_reflection_crt_score": [2], "working_memory_rspan_score": [.5],
        }),
        "interruption": pd.DataFrame({
            "source_participant_id": [501, 501], "task_code": ["LD", "PM"],
            "interrupt_group": ["rest", "rest"], "pre_accuracy": [.8, .7],
            "post_accuracy": [.9, .8], "pre_mean_rt_seconds": [.9, 1.1],
            "post_mean_rt_seconds": [.8, 1.0], "accuracy_delta": [.1, .1],
        }),
    }
    path = report(frames, tmp_path)
    text = path.read_text(encoding="utf-8")
    assert "Final mart rows: **2**. Distinct youth represented: **1**" in text
    assert "more than one task" in text
    assert "not identifiable" in text
    assert "How the five datasets were integrated" in text
    assert "Nulls in every Gold column" not in text
    assert (tmp_path / "usage_scatter.png").exists()
    assert (tmp_path / "q7_by_duration.png").exists()
