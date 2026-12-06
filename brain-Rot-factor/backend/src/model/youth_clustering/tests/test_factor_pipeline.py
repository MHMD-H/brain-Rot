"""Verification tests for the integrated factor multi-feature youth clustering pipeline."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from factor_preprocessing import COLUMNS, KEY, OUTCOME, validate_requested_columns
from train_factor import run


def make_realistic_final_mart(csv_path: Path, n_youth: int = 600) -> Path:
    rng = np.random.default_rng(42)
    countries = [
        "DE", "FR", "IT", "ES", "PL", "NL", "BE", "AT", "SE", "DK",
        "FI", "IE", "PT", "EL", "CZ", "HU", "RO", "BG", "HR", "SK",
        "SI", "LT", "LV", "EE", "CY", "LU", "MT",
    ]
    country_offset = {c: rng.normal(0.0, 0.4) for c in countries}
    hours = np.clip(rng.lognormal(mean=0.75, sigma=0.75, size=n_youth), 0.0, 24.0)
    hours[:15] = rng.uniform(13.0, 23.0, size=15)

    ages = rng.choice([16, 17, 18], size=n_youth, p=[0.22, 0.24, 0.54])
    genders = rng.choice(["female", "male", "Unknown"], size=n_youth, p=[0.49, 0.48, 0.03])
    assigned_countries = rng.choice(countries, size=n_youth)

    rows = []
    final_id = 1
    for i in range(n_youth):
        age = int(ages[i])
        gender = genders[i]
        country = assigned_countries[i]
        hrs = float(round(hours[i], 3))
        is_mf = gender in ("male", "female")
        is_18 = age == 18

        base = {col: np.nan for col in COLUMNS}
        base.update({
            "final_mart_id": final_id,
            KEY: 1000 + i,
            "fl579_youth_respondent_id": 50000 + i,
            "age_years": age,
            "country": country,
            "gender_group": gender,
            "youth_social_media_hours": hrs,
            "social_hours_band_start": int(np.floor(hrs)),
            OUTCOME: np.nan if i % 19 == 0 else int((i % 5) + 1),
            "parent_response_count": 25 if is_mf else np.nan,
            "parent_avg_total_screen_hours": round(2.8 + 0.3 * (age - 16) + country_offset[country], 3) if is_mf else np.nan,
            "parent_avg_perceived_impact_ordinal": round(3.1 + 0.1 * (age - 16), 3) if is_mf else np.nan,
            "ukhls_response_count": 40 if is_mf else np.nan,
            "ukhls_avg_loneliness_score": round(1.5 + 0.2 * (gender == "female") + 0.08 * (age - 16), 3) if is_mf else np.nan,
            "ukhls_avg_ghq_caseness_score": round(2.0 + 0.5 * (gender == "female") + 0.2 * (age - 16), 3) if is_mf else np.nan,
            "parent_matched": 1 if is_mf else 0,
            "ukhls_matched": 1 if is_mf else 0,
            "mendeley_matched": 1 if is_18 else 0,
            "interruption_matched": 1 if is_18 else 0,
        })

        if is_18:
            for tier in ("low", "high"):
                dup = base.copy()
                dup["final_mart_id"] = final_id
                dup["crt_performance_group"] = tier
                dup["mendeley_response_count"] = 10
                dup["mendeley_avg_crt_score"] = 1.4
                dup["mendeley_avg_rspan_score"] = 0.65
                dup["interruption_task_code"] = f"task_{tier}"
                dup["interruption_paired_task_count"] = 20
                dup["interruption_participant_count"] = 20
                dup["interruption_avg_post_rt_seconds"] = 1.75
                dup["interruption_avg_accuracy_delta"] = -0.02
                rows.append(dup)
                final_id += 1
        else:
            rows.append(base)
            final_id += 1

    pd.DataFrame(rows, columns=COLUMNS).to_csv(csv_path, index=False, header=False)
    return csv_path


class FactorPipelineTests(unittest.TestCase):
    def test_guards_reject_q7_ids_and_age18_only_columns(self):
        with self.assertRaises(ValueError):
            validate_requested_columns([OUTCOME, "age_years"])
        with self.assertRaises(ValueError):
            validate_requested_columns([KEY, "youth_social_media_hours"])
        with self.assertRaises(ValueError):
            validate_requested_columns(["mendeley_avg_crt_score", "age_years"])
        with self.assertRaises(ValueError):
            validate_requested_columns(["interruption_avg_post_rt_seconds", "age_years"])

    def test_pca_multifeature_prevents_age18_and_outlier_collapse(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            csv_path = make_realistic_final_mart(tmp_path / "final-mart.csv", n_youth=600)
            out_dir = tmp_path / "out"

            report = run(
                path=csv_path,
                output=out_dir,
                mode="pca_multifeature",
                k_values=range(3, 8),
                min_cluster_pct=0.03,
            )

            self.assertEqual(report["distinct_youth"], 600)
            self.assertGreater(report["source_rows"], 600)
            self.assertEqual(report["train_rows"] + report["test_rows"], 600)
            self.assertEqual(sum(c["size"] for c in report["clusters"]), 600)

            mean_ages = [c["mean_age"] for c in report["clusters"]]
            self.assertLess(min(mean_ages), 17.0)
            self.assertGreater(max(mean_ages), 17.4)

            self.assertGreaterEqual(report["train_metrics"]["smallest_cluster"], int(report["train_rows"] * 0.03))
            baseline = report["naive_multifeature_baseline"]
            self.assertIsNotNone(baseline)
            self.assertGreater(report["train_metrics"]["silhouette"], baseline["train_silhouette"])
            self.assertGreater(report["test_metrics"]["silhouette"], baseline["test_silhouette"])

            model = joblib.load(out_dir / "youth_kmeans_pipeline.joblib")
            summary = json.loads((out_dir / "cluster_summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["selected_k"], model.named_steps["kmeans"].n_clusters)

    def test_all_feature_modes_run_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            csv_path = make_realistic_final_mart(tmp_path / "final-mart.csv", n_youth=300)
            for mode in ("pca_multifeature", "balanced_multifeature", "behavior_only"):
                out_dir = tmp_path / f"out_{mode}"
                report = run(path=csv_path, output=out_dir, mode=mode, k_values=[3, 4], include_baseline=False)
                self.assertEqual(report["feature_mode"], mode)
                self.assertEqual(sum(c["size"] for c in report["clusters"]), 300)


if __name__ == "__main__":
    unittest.main(verbosity=2)
