"""Unit tests for final_mart_prediction (runs with both python and pytest)."""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import COLUMNS, KEY, RAW_KEY, RAW_TARGET, TARGET
from data import FinalMartData
from ordinal import OrdinalDecompositionClassifier, SoftVotingEnsemble
from preprocessing import make_preprocessor, numeric_distribution
from raw_features import build_raw_youth_features
from training import split_youth
from sklearn.linear_model import LogisticRegression


def scenario(**changes):
    row = dict.fromkeys(COLUMNS)
    row.update({
        KEY: "a", "fl579_youth_mart_id": 1, "age_years": 18,
        "country": "A", "gender_group": "female", "youth_social_media_hours": 2,
        TARGET: 3, "parent_matched": 1, "ukhls_matched": 1,
        "mendeley_matched": 1, "interruption_matched": 1,
        "crt_performance_group": "low", "mendeley_avg_crt_score": 1,
        "mendeley_avg_rspan_score": .2, "interruption_task_code": "x",
        "interruption_avg_post_rt_seconds": .4, "interruption_avg_accuracy_delta": -.1,
    })
    row.update(changes)
    return row


class FinalMartPredictionTests(unittest.TestCase):
    def test_aggregation_equal_weights_distinct_scenarios(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = [
                scenario(),
                scenario(interruption_task_code="y", interruption_avg_post_rt_seconds=.8),
                scenario(crt_performance_group="high", mendeley_avg_crt_score=3, interruption_avg_post_rt_seconds=.8),
                scenario(crt_performance_group="high", mendeley_avg_crt_score=3, interruption_task_code="y",
                         interruption_avg_post_rt_seconds=1.2),
            ]
            youth, detail = FinalMartData(Path(tmp) / "input.csv").aggregate_youth(pd.DataFrame(rows))
            self.assertEqual(len(youth), 1)
            self.assertEqual(detail["multi_scenario_youth"], 1)
            self.assertAlmostEqual(youth.iloc[0]["mendeley_avg_crt_score"], 2.0)
            self.assertAlmostEqual(youth.iloc[0]["interruption_avg_post_rt_seconds"], 0.8)
            self.assertNotIn("interruption_task_code", youth)

    def test_aggregation_rejects_conflicting_q7(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = pd.DataFrame([scenario(), scenario(**{TARGET: 4})])
            with self.assertRaisesRegex(ValueError, "stable"):
                FinalMartData(Path(tmp) / "input.csv").aggregate_youth(rows)

    def test_aggregate_all_youth_keeps_ages_16_17_without_crashing(self):
        with tempfile.TemporaryDirectory() as tmp:
            r16 = scenario(**{
                KEY: "y16", "age_years": 16, "mendeley_matched": 0, "interruption_matched": 0,
                "crt_performance_group": np.nan, "mendeley_avg_crt_score": np.nan,
                "mendeley_avg_rspan_score": np.nan, "interruption_task_code": np.nan,
                "interruption_avg_post_rt_seconds": np.nan, "interruption_avg_accuracy_delta": np.nan,
            })
            r18 = scenario(**{KEY: "y18", "age_years": 18})
            youth, _ = FinalMartData(Path(tmp) / "input.csv").aggregate_all_youth(pd.DataFrame([r16, r18]))
            self.assertEqual(len(youth), 2)
            self.assertEqual(set(youth["age_years"]), {16, 18})

    def test_split_and_training_only_imputation(self):
        rows = pd.DataFrame([
            scenario(**{KEY: f"y{i}", TARGET: i % 5 + 1, "youth_social_media_hours": float(i)})
            for i in range(50)
        ])
        train, test = split_youth(rows)
        self.assertFalse(set(train[KEY]) & set(test[KEY]))
        audit = numeric_distribution(train, ["youth_social_media_hours"])
        transformer = make_preprocessor(audit, scale=True)
        transformer.fit(train[["youth_social_media_hours", "country", "gender_group"]])
        fitted = transformer.named_transformers_["youth_social_media_hours"].named_steps["impute"]
        expected = (
            train["youth_social_media_hours"].median()
            if audit["youth_social_media_hours"]["imputation"] == "median"
            else train["youth_social_media_hours"].mean()
        )
        self.assertAlmostEqual(fitted.statistics_[0], expected)
        self.assertEqual(len(transformer.transform(test[["youth_social_media_hours", "country", "gender_group"]])), len(test))

    def test_raw_features_exclude_ids_target_and_weights(self):
        raw_df = pd.DataFrame({
            RAW_KEY: [101, 102],
            "serialid": [1, 2],
            "sd2": ["16 years old", "18 years old"],
            "isocntry": ["DE", "FR"],
            "sd1": ["A boy", "A girl"],
            "q5": ["Very positive impact", "Rather negative impact"],
            "q8_1": ["Totally agree", "Tend to disagree"],
            "q3_2_hr": [1, 4],
            "q3_2_min": [30, 0],
            RAW_TARGET: ["Very positive", "Rather negative"],
            "w1": [1.1, 0.9],
        })
        X, num_cols, ohe_cols, te_cols = build_raw_youth_features(raw_df, include_mart_context=False)
        for forbidden in (RAW_KEY, "serialid", RAW_TARGET, "w1"):
            self.assertNotIn(forbidden, X.columns)
        self.assertEqual(X["q5_ord"].tolist(), [1.0, 4.0])
        self.assertAlmostEqual(X["q3_2_hours"].iloc[0], 1.5)
        self.assertTrue(len(num_cols) > 0 and len(ohe_cols) > 0 and len(te_cols) > 0)

    def test_ordinal_decomposition_and_soft_ensemble(self):
        rng = np.random.default_rng(7)
        X = rng.normal(size=(120, 4))
        y = np.clip((X[:, 0] + 3.0).round().astype(int), 1, 5)
        ord_clf = OrdinalDecompositionClassifier(max_iter=20, min_samples_leaf=5).fit(X, y)
        probs = ord_clf.predict_proba(X[:10])
        self.assertEqual(probs.shape, (10, len(np.unique(y))))
        self.assertTrue(np.allclose(probs.sum(axis=1), 1.0))
        ens = SoftVotingEnsemble([("lr", LogisticRegression(max_iter=200)), ("ord", ord_clf)]).fit(X, y)
        preds = ens.predict(X[:10])
        self.assertEqual(len(preds), 10)

    def test_end_to_end_run_with_synthetic_mart_and_raw(self):
        from training import run
        rng = np.random.default_rng(42)
        rows = []
        raw_rows = []
        q7_labels = ["Very positive", "Rather positive", "Neither positive nor negative", "Rather negative", "Very negative"]
        q5_labels = ["Very positive impact", "Rather positive impact", "Neither positive nor negative impact", "Rather negative impact", "Very negative impact"]
        for i in range(60):
            q7_code = (i % 5) + 1
            uid = 10000 + i
            rows.append(scenario(**{
                "final_mart_id": i + 1,
                KEY: uid,
                "fl579_youth_mart_id": i + 1,
                "age_years": 18,
                "country": "DE" if i % 2 == 0 else "FR",
                "gender_group": "female" if i % 3 == 0 else "male",
                "youth_social_media_hours": float((i % 6) + 1),
                TARGET: q7_code,
                "parent_avg_total_screen_hours": 3.0 + (i % 3),
                "ukhls_avg_loneliness_score": 1.6,
                "ukhls_avg_ghq_caseness_score": 2.5,
            }))
            raw_rows.append({
                RAW_KEY: uid,
                "serialid": i + 1,
                "sd2": "18 years old",
                "isocntry": "DE" if i % 2 == 0 else "FR",
                "language": "de" if i % 2 == 0 else "fr",
                "d4a": "RegionA",
                "sd1": "A girl" if i % 3 == 0 else "A boy",
                "q5": q5_labels[q7_code - 1],
                "q4_1": "Too much" if q7_code >= 4 else "About the right amount",
                "q4_2": "Too much" if q7_code >= 4 else "About the right amount",
                "q8_1": "Totally agree" if q7_code <= 2 else "Totally disagree",
                "q3_2_hr": (i % 6) + 1,
                "q3_2_min": 0,
                RAW_TARGET: q7_labels[q7_code - 1],
                "w1": 1.0,
            })
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            mart_csv = tmp_path / "mart.csv"
            raw_csv = tmp_path / "raw.csv"
            out_dir = tmp_path / "out"
            pd.DataFrame(rows, columns=COLUMNS).to_csv(mart_csv, index=False, header=False)
            pd.DataFrame(raw_rows).to_csv(raw_csv, index=False)
            report = run(mart_csv, out_dir, algorithms=("ordinal_logistic", "hist_gradient_boosting"), raw_youth_path=raw_csv)
            self.assertIn("ordinal_logistic_integrated", report["experiments"])
            self.assertIn("matched_age18_enriched", report["comparisons"])
            self.assertTrue((out_dir / "report.md").is_file())
            self.assertTrue((out_dir / "report.json").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
