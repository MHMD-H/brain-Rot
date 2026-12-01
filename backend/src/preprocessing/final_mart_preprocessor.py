"""Prepare one youth row per person from the exported final mart."""

import argparse
import csv
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder


DEFAULT_CSV = Path(r"C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv")
OUTPUT = Path(__file__).with_name("output")
KEY = "fl579_youth_mart_id"
OUTCOME = "youth_perceived_impact_ordinal"
ALLOWED_FEATURES = {"age_years", "youth_social_media_hours", "gender_group", "country"}
COLUMNS = [
    "final_mart_id", KEY, "fl579_youth_respondent_id", "age_years", "country",
    "gender_group", "youth_social_media_hours", "social_hours_band_start",
    OUTCOME, "parent_response_count", "parent_avg_total_screen_hours",
    "parent_avg_perceived_impact_ordinal", "ukhls_response_count",
    "ukhls_avg_loneliness_score", "ukhls_avg_ghq_caseness_score",
    "crt_performance_group", "mendeley_response_count", "mendeley_avg_crt_score",
    "mendeley_avg_rspan_score", "interruption_task_code",
    "interruption_paired_task_count", "interruption_participant_count",
    "interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta",
    "rt_first_tertile_seconds", "rt_second_tertile_seconds", "parent_matched",
    "ukhls_matched", "mendeley_matched", "interruption_matched",
]


def make_pipeline(numeric, categorical, add_missing_indicators=False):
    """Create an unfitted encoder/scaler for the requested youth columns."""
    steps = []
    if numeric:
        steps.append(("number", Pipeline([
            ("median", SimpleImputer(strategy="median", add_indicator=add_missing_indicators,
                                     keep_empty_features=True)),
            ("normalize", MinMaxScaler()),
        ]), numeric))
    if categorical:
        steps.append(("category", Pipeline([
            ("missing", SimpleImputer(strategy="constant", fill_value="Unknown")),
            ("one_hot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]), categorical))
    return ColumnTransformer(steps)


class FinalMartPreprocessor:
    def __init__(self, path):
        self.path = Path(path)

    def load(self):
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        with self.path.open(encoding="utf-8-sig", newline="") as file:
            first = next(csv.reader(file), None)
        if first is None or len(first) != len(COLUMNS):
            raise ValueError("The final mart CSV must have 30 columns")
        has_header = first[0] == "final_mart_id"
        return pd.read_csv(self.path, header=0 if has_header else None,
                           names=COLUMNS, na_values=["NULL", ""])

    def prepare(self, numeric_columns, categorical_columns):
        """Return processed features and separate IDs/Q7, with no train/test split."""
        numeric = list(numeric_columns)
        categorical = list(categorical_columns)
        selected = numeric + categorical
        if not selected or len(selected) != len(set(selected)):
            raise ValueError("Choose each feature once")
        if set(selected) - ALLOWED_FEATURES:
            raise ValueError("Only youth age, hours, gender and country are features; IDs, Q7 and unmatched source summaries are excluded")

        df = self.load()
        if df[KEY].isna().any():
            raise ValueError("A youth ID is missing")
        # The Gold join repeats some youth. Do not keep an arbitrary row if
        # a selected feature or Q7 differs between those copies.
        conflicts = df.groupby(KEY)[selected + [OUTCOME]].nunique(dropna=False).gt(1).any()
        if conflicts.any():
            raise ValueError(f"Repeated youth have conflicting columns: {list(conflicts[conflicts].index)}")
        youth = df.drop_duplicates(KEY).copy()
        for column in numeric:
            converted = pd.to_numeric(youth[column], errors="coerce")
            if (youth[column].notna() & converted.isna()).any():
                raise ValueError(f"Non-numeric value in {column}")
            youth[column] = converted
        age = pd.to_numeric(youth["age_years"], errors="coerce")
        hours = pd.to_numeric(youth["youth_social_media_hours"], errors="coerce")
        if (age.notna() & ~age.between(16, 18)).any() or (hours.notna() & ~hours.between(0, 24)).any():
            raise ValueError("Age must be 16–18 and youth hours must be 0–24")

        self.pipeline = make_pipeline(numeric, categorical)
        input_df = youth[selected].copy()
        if categorical:
            input_df[categorical] = input_df[categorical].astype("object").where(
                input_df[categorical].notna(), np.nan
            )
        values = self.pipeline.fit_transform(input_df)
        features = pd.DataFrame(values, columns=self.pipeline.get_feature_names_out())
        context = youth[[KEY, OUTCOME]].reset_index(drop=True)
        if features.isna().any().any():
            raise ValueError("Missing values remain after preprocessing")
        self.report = {
            "source_rows": len(df), "distinct_youth": len(youth),
            "extra_rows_from_join": len(df) - len(youth),
            "q7_missing_youth": int(context[OUTCOME].isna().sum()),
            "numeric_columns": numeric, "categorical_columns": categorical,
            "feature_columns": list(features.columns),
            "missing_before": youth[selected].isna().sum().astype(int).to_dict(),
            "fitted_on_all_youth": True,
            "csv_checked_against_sql": False,
        }
        return features, context

    def save(self, output_dir, features, context):
        output = Path(output_dir)
        output.mkdir(parents=True, exist_ok=True)
        features.to_csv(output / "features.csv", index=False)
        context.to_csv(output / "context.csv", index=False)
        joblib.dump(self.pipeline, output / "preprocessing_pipeline.joblib")
        (output / "preprocessing_report.json").write_text(
            json.dumps(self.report, indent=2), encoding="utf-8"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    processor = FinalMartPreprocessor(args.path)
    features, context = processor.prepare(
        ["age_years", "youth_social_media_hours"], ["gender_group", "country"]
    )
    processor.save(args.output, features, context)
    print(json.dumps({key: processor.report[key] for key in
                      ("source_rows", "distinct_youth", "q7_missing_youth")}, indent=2))


if __name__ == "__main__":
    main()
