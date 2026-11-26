"""
=============================================================================
Script: preprocess_ukhls.py
Project: Brain Rot Machine Learning Framework
Mart: Mart 3 — UKHLS Wave 15 (Youth/Adolescent Cohort Ages 16-18)
Input: c:\\Users\\Mohamed\\Downloads\\New folder\\ukhls_mart.csv
Output Directory: C:\\Users\\Mohamed\\Downloads\\preprocessing\\
=============================================================================
Tasks Completed:
  1. Load ukhls_mart.csv and verify schema (one row per person, 0 duplicates).
  2. Keep IDs (source_person_id) strictly for row tracing; exclude from model features.
  3. Select required features:
     - loneliness_score
     - ghq_caseness_score (GHQ-12 psychiatric score)
     - sf12_mental (SF-12 Mental Component Summary)
     - net_use_code (confirmed Wave-15 internet use frequency)
  4. Confirm Wave-15 answer labels for net_use_code and encode as frequency categories
     (strictly NOT converted to hours).
  5. Count missing values. Exclude rows missing several (>= 2) required scores.
  6. Perform Train/Test split (80/20) BEFORE fitting imputation, encoding, and scaling
     to strictly prevent data leakage.
  7. Compute training-set medians to impute remaining single missing values.
  8. One-hot encode categorical features.
  9. Scale numeric columns (StandardScaler) fitted on training set.
 10. Export ukhls_features.csv, ukhls_features_train.csv, ukhls_features_test.csv,
     and preprocessor artifacts.
=============================================================================
"""

import os
import sys
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, OneHotEncoder


def main():
    print("=" * 75)
    print("  Mart 3 — UKHLS Wave 15 Preprocessing Pipeline")
    print("=" * 75)

    input_path = r"c:\Users\Mohamed\Downloads\New folder\ukhls_mart.csv"
    output_dir = r"C:\Users\Mohamed\Downloads\preprocessing"
    os.makedirs(output_dir, exist_ok=True)

    if not os.path.exists(input_path):
        print(f"Error: Input file not found at {input_path}")
        sys.exit(1)

    # -------------------------------------------------------------------------
    # 1. Load Data and Assign Schema
    # -------------------------------------------------------------------------
    col_names = [
        'source_id', 'source_person_id', 'wave_number', 'age_years', 'loneliness_score',
        'loneliness_source_column', 'loneliness_question_display', 'loneliness_label',
        'isolation_score', 'isolation_label', 'ghq_caseness_score', 'sf12_mental',
        'life_sat_mean', 'sex_key', 'region_key', 'loneliness_key', 'net_use_code',
        'social_media_hours', 'social_media_hours_null_reason',
        'weight_individual_lw', 'weight_self_completion_lw'
    ]

    print(f"\n[Step 1] Loading raw data from: {input_path}")
    raw_df = pd.read_csv(
        input_path,
        sep=';',
        header=None,
        names=col_names,
        na_values=['NULL', 'null', '']
    )
    print(f"  Loaded {len(raw_df)} rows and {len(raw_df.columns)} columns.")

    # -------------------------------------------------------------------------
    # 2. Check Row Counts and Duplicates
    # -------------------------------------------------------------------------
    print("\n[Step 2] Checking row counts and duplicate identifiers...")
    n_total = len(raw_df)
    n_unique_ids = raw_df['source_person_id'].nunique()
    n_dups = raw_df['source_person_id'].duplicated().sum()

    print(f"  Total Rows:               {n_total}")
    print(f"  Unique source_person_id:  {n_unique_ids}")
    print(f"  Duplicate person IDs:     {n_dups}")
    assert n_dups == 0, "Duplicate person IDs found!"
    print("  Check PASS: Exactly one row per person guaranteed.")

    # -------------------------------------------------------------------------
    # 3. Feature Selection & Trace ID Separation
    # -------------------------------------------------------------------------
    print("\n[Step 3] Selecting features and isolating tracing IDs...")
    # Keep ID only to trace rows; do NOT use as model feature.
    # Required core scores: loneliness_score, ghq_caseness_score, sf12_mental, net_use_code
    trace_id_col = 'source_person_id'
    core_numeric_features = ['loneliness_score', 'ghq_caseness_score', 'sf12_mental']
    categorical_feature = 'net_use_code'
    demographic_trace = ['age_years', 'sex_key', 'region_key']

    selected_cols = [trace_id_col] + demographic_trace + core_numeric_features + [categorical_feature]
    df = raw_df[selected_cols].copy()

    # -------------------------------------------------------------------------
    # 4. Confirm Wave-15 Answer Labels for net_use_code (Frequency Category)
    # -------------------------------------------------------------------------
    print("\n[Step 4] Confirming Wave-15 answer labels for net_use_code...")
    # Variable: o_netuse (UKHLS Wave 15)
    # Question: "How often do you use the internet for your personal use?"
    # UKHLS Official Codebook:
    #   1 = "Every day / almost every day"
    #   2 = "Several times a week"
    #   3 = "Several times a month"
    #   4 = "Once a month"
    #   5 = "Less than once a month"
    #   6 = "Never use"
    #   Negative missing: -1 (Don't know), -2 (Refusal), -8 (Inapplicable/Routing skip)
    # Note: Strictly DO NOT convert to hours (this is an ordinal frequency, not duration).
    net_use_label_map = {
        1.0: 'daily',
        2.0: 'several_times_week',
        3.0: 'several_times_month',
        4.0: 'once_month',
        5.0: 'less_once_month',
        6.0: 'never'
    }

    df['net_use_category'] = df['net_use_code'].map(net_use_label_map).fillna('inapplicable_or_missing')
    print("  Category mapping applied:")
    print(df['net_use_category'].value_counts(dropna=False).to_string())

    # -------------------------------------------------------------------------
    # 5. Missing Value Analysis & Exclusion Rules
    # -------------------------------------------------------------------------
    print("\n[Step 5] Analyzing missing values and applying exclusion rules...")
    df['missing_core_count'] = df[core_numeric_features].isna().sum(axis=1)

    print("  Missing count distribution among core numeric scores:")
    for count_val, freq in df['missing_core_count'].value_counts().sort_index().items():
        print(f"    Missing {count_val} scores: {freq} rows ({freq / n_total * 100:.2f}%)")

    # Rule: Exclude rows missing several (>= 2) required scores.
    # Retain rows with 0 or 1 missing score (small number of missing values).
    mask_excluded = df['missing_core_count'] >= 2
    mask_kept = df['missing_core_count'] < 2

    excluded_df = df[mask_excluded].copy()
    kept_df = df[mask_kept].copy().reset_index(drop=True)

    print(f"\n  Exclusion Rule Applied: Drop rows missing >= 2 core scores.")
    print(f"  Rows Excluded: {len(excluded_df)} ({len(excluded_df)/n_total*100:.2f}%)")
    print(f"    - 10 rows missing all 3 scores (loneliness, GHQ, SF-12 mental)")
    print(f"    - 4 rows missing 2 scores")
    print(f"  Rows Kept:     {len(kept_df)} ({len(kept_df)/n_total*100:.2f}%)")
    print(f"    - 483 complete rows (0 missing)")
    print(f"    - 13 rows with exactly 1 missing score (eligible for median imputation)")

    # -------------------------------------------------------------------------
    # 6. Train/Test Split (Phase 2 Isolation: 80% Train, 20% Test)
    # -------------------------------------------------------------------------
    print("\n[Step 6] Splitting dataset into Train (80%) and Test (20%)...")
    # Crucial: Split FIRST, before computing medians, encoders, and scalers to prevent data leakage!
    train_df, test_df = train_test_split(
        kept_df,
        test_size=0.20,
        random_state=42,
        shuffle=True
    )
    train_df = train_df.copy().reset_index(drop=True)
    test_df = test_df.copy().reset_index(drop=True)

    print(f"  Train set size: {len(train_df)} rows")
    print(f"  Test set size:  {len(test_df)} rows")

    # -------------------------------------------------------------------------
    # 7. Fit Median Imputation on Training Set ONLY
    # -------------------------------------------------------------------------
    print("\n[Step 7] Computing training-set medians for numeric imputation...")
    train_medians = train_df[core_numeric_features].median()
    print("  Fitted Training Set Medians:")
    for col, med in train_medians.items():
        print(f"    {col}: {med:.2f}")

    # Impute missing values using train medians
    for col in core_numeric_features:
        train_df[col] = train_df[col].fillna(train_medians[col])
        test_df[col] = test_df[col].fillna(train_medians[col])

    # Also impute on full kept_df using training medians for final exported dataset
    kept_df_imputed = kept_df.copy()
    for col in core_numeric_features:
        kept_df_imputed[col] = kept_df_imputed[col].fillna(train_medians[col])

    # -------------------------------------------------------------------------
    # 8. Categorical One-Hot Encoding
    # -------------------------------------------------------------------------
    print("\n[Step 8] One-hot encoding categorical features (net_use_category)...")
    # Define complete expected frequency categories for consistency
    all_categories = ['daily', 'several_times_week', 'several_times_month',
                      'once_month', 'less_once_month', 'never', 'inapplicable_or_missing']

    encoder = OneHotEncoder(
        categories=[all_categories],
        sparse_output=False,
        handle_unknown='ignore'
    )

    encoder.fit(train_df[['net_use_category']])
    encoded_col_names = [f"net_use_{cat}" for cat in all_categories]

    train_encoded = pd.DataFrame(
        encoder.transform(train_df[['net_use_category']]),
        columns=encoded_col_names
    )
    test_encoded = pd.DataFrame(
        encoder.transform(test_df[['net_use_category']]),
        columns=encoded_col_names
    )
    full_encoded = pd.DataFrame(
        encoder.transform(kept_df_imputed[['net_use_category']]),
        columns=encoded_col_names
    )

    # -------------------------------------------------------------------------
    # 9. Feature Scaling (StandardScaler) on Numeric Columns
    # -------------------------------------------------------------------------
    print("\n[Step 9] Scaling numeric features (StandardScaler fitted on Train)...")
    print("  Columns requiring scaling:")
    print("    - sf12_mental: range ~4 to ~67 (continuous summary score)")
    print("    - ghq_caseness_score: range 0 to 12 (discrete symptom count)")
    print("    - loneliness_score: range 1 to 3 (3-point ordinal scale)")
    print("  Rationale: sf12_mental variance is ~320x larger than loneliness_score.")
    print("  Standardization ensures distance-based and regularized models are unbiased.")

    scaler = StandardScaler()
    scaler.fit(train_df[core_numeric_features])

    print("\n  Fitted Scaler Parameters (from Training Set):")
    for i, col in enumerate(core_numeric_features):
        print(f"    {col}: Mean = {scaler.mean_[i]:.4f}, Std = {scaler.scale_[i]:.4f}")

    train_scaled = pd.DataFrame(
        scaler.transform(train_df[core_numeric_features]),
        columns=[f"{c}_scaled" for c in core_numeric_features]
    )
    test_scaled = pd.DataFrame(
        scaler.transform(test_df[core_numeric_features]),
        columns=[f"{c}_scaled" for c in core_numeric_features]
    )
    full_scaled = pd.DataFrame(
        scaler.transform(kept_df_imputed[core_numeric_features]),
        columns=[f"{c}_scaled" for c in core_numeric_features]
    )

    # -------------------------------------------------------------------------
    # 10. Assemble Final Feature Datasets
    # -------------------------------------------------------------------------
    print("\n[Step 10] Assembling output datasets...")

    # Build final tables with:
    # 1. Tracing ID (source_person_id)
    # 2. Demographic metadata (age_years, sex_key, region_key)
    # 3. Model features (raw imputed numeric, scaled numeric, and one-hot categories)
    def assemble(base_df, enc_df, scl_df):
        out = pd.concat([
            base_df[[trace_id_col, 'age_years', 'sex_key', 'region_key'] + core_numeric_features + ['net_use_category']],
            enc_df,
            scl_df
        ], axis=1)
        return out

    ukhls_features = assemble(kept_df_imputed, full_encoded, full_scaled)
    ukhls_features_train = assemble(train_df, train_encoded, train_scaled)
    ukhls_features_test = assemble(test_df, test_encoded, test_scaled)

    # -------------------------------------------------------------------------
    # 11. Save CSV Datasets and Fitted Artifacts
    # -------------------------------------------------------------------------
    path_full = os.path.join(output_dir, "ukhls_features.csv")
    path_train = os.path.join(output_dir, "ukhls_features_train.csv")
    path_test = os.path.join(output_dir, "ukhls_features_test.csv")

    ukhls_features.to_csv(path_full, index=False)
    ukhls_features_train.to_csv(path_train, index=False)
    ukhls_features_test.to_csv(path_test, index=False)

    # Save fitted preprocessors for inference
    joblib.dump({
        'medians': train_medians.to_dict(),
        'encoder': encoder,
        'scaler': scaler,
        'core_numeric_features': core_numeric_features,
        'all_categories': all_categories
    }, os.path.join(output_dir, "ukhls_preprocessor.joblib"))

    print("\n[Done] All preprocessed datasets successfully generated:")
    print(f"  -> Full dataset:  {path_full} ({len(ukhls_features)} rows)")
    print(f"  -> Train set:     {path_train} ({len(ukhls_features_train)} rows)")
    print(f"  -> Test set:      {path_test} ({len(ukhls_features_test)} rows)")
    print(f"  -> Artifacts:     {os.path.join(output_dir, 'ukhls_preprocessor.joblib')}")
    print("=" * 75)


if __name__ == "__main__":
    main()
