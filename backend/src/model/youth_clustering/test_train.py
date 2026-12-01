import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from train import FEATURES, run
from final_mart_preprocessor import COLUMNS, KEY, OUTCOME


def test_grid_and_held_out_model_use_distinct_youth(tmp_path: Path):
    rows = []
    for person in range(180):
        row = {column: np.nan for column in COLUMNS}
        row.update({
            "final_mart_id": person + 1,
            KEY: person + 1,
            "age_years": 16 + person % 3,
            "gender_group": "female" if person % 2 else "male",
            "country": "GB",
            "youth_social_media_hours": (person % 20) / 2,
            OUTCOME: (person % 5) + 1,
        })
        rows.append(row)
    for person in range(30):
        duplicate = rows[person].copy()
        duplicate["final_mart_id"] = 181 + person
        rows.append(duplicate)
    csv = tmp_path / "final-mart.csv"
    output = tmp_path / "out"
    pd.DataFrame(rows, columns=COLUMNS).to_csv(csv, index=False, header=False)

    result = run(csv, output, k_values=[2, 3])
    assert result["source_rows"] == 210
    assert result["distinct_youth"] == 180
    assert result["train_rows"] + result["test_rows"] == 180
    assert result["selected_k"] in (2, 3)
    assert sum(c["size"] for c in result["clusters"]) == 180
    assert all(sum(c["q7_counts"].values()) == c["size"] for c in result["clusters"])
    assert result["feature_columns"] == FEATURES
    assert OUTCOME not in result["feature_columns"]
    assert KEY not in result["feature_columns"]
    model = joblib.load(output / "youth_kmeans_pipeline.joblib")
    assert model.named_steps["kmeans"].n_clusters == result["selected_k"]
    scaler = model.named_steps["preprocess"].named_transformers_["number"].named_steps["normalize"]
    assert scaler.n_samples_seen_ == result["train_rows"]
    assert json.loads((output / "cluster_summary.json").read_text(encoding="utf-8"))["selected_k"] == result["selected_k"]
