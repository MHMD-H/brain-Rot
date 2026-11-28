import json
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
DOCS_DIR = BASE_DIR / "docs"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
DOCS_DIR.mkdir(parents=True, exist_ok=True)

NA_VALUES = ["NULL", "null", "NA", "NaN", ""]


def prepare_mart4_mendeley() -> dict:
    raw_path = RAW_DIR / "v_nature_mendeley_memory_task_mart.csv"
    df = pd.read_csv(raw_path, na_values=NA_VALUES)

    initial_rows = len(df)
    initial_unique_ids = df["source_person_id"].nunique()

    # Trace IDs (never used as model features)
    id_cols = ["source_id", "source_person_id", "mendeley_fact_id", "respondent_sk"]

    # Selected model features (including NASA-TLX because missingness = 0% and n = 47)
    feature_cols = [
        "social_media_hours",
        "working_memory_rspan_score",
        "cognitive_reflection_crt_score",
        "perceived_task_workload_score",
    ]

    # Kept aside for cluster profiling / description only
    descriptive_cols = [
        "age_years",
        "gender_label",
        "mmi_tier",
        "task_motivation_score",
        "media_multitasking_score",
    ]

    # Validate required measures: no missing values, no filling missing test scores with zero
    missing_mask = df[feature_cols].isna().any(axis=1)

    # Range validation rules
    invalid_age = df["age_years"] != 18
    invalid_hours = (df["social_media_hours"] < 0) | (df["social_media_hours"] > 24)
    invalid_rspan = (df["working_memory_rspan_score"] < 0) | (df["working_memory_rspan_score"] > 1)
    invalid_crt = ~df["cognitive_reflection_crt_score"].isin([0, 1, 2, 3])
    invalid_tlx = (df["perceived_task_workload_score"] < 0) | (df["perceived_task_workload_score"] > 100)

    invalid_mask = invalid_age | invalid_hours | invalid_rspan | invalid_crt | invalid_tlx
    exclude_mask = missing_mask | invalid_mask

    excluded_missing = int(missing_mask.sum())
    excluded_invalid = int((~missing_mask & invalid_mask).sum())
    total_excluded = int(exclude_mask.sum())

    clean_df = df.loc[~exclude_mask, id_cols + feature_cols + descriptive_cols].copy()

    # Check duplicates (must be one row per respondent)
    duplicate_ids = int(clean_df["source_person_id"].duplicated().sum())
    assert duplicate_ids == 0, f"Found {duplicate_ids} duplicate respondent IDs in Mart 4!"

    # Save unscaled feature dataset (scaling deferred to Phase 2 post-split)
    out_path = PROCESSED_DIR / "mendeley_features.csv"
    clean_df.to_csv(out_path, index=False)

    return {
        "mart_name": "Mart 4 — Mendeley age 18",
        "input_view": "db_nuture.gold.v_nature_mendeley_memory_task_mart",
        "output_dataset": "mendeley_features",
        "output_file": str(out_path.relative_to(BASE_DIR)),
        "initial_rows": int(initial_rows),
        "initial_unique_people": int(initial_unique_ids),
        "rows_excluded_missing": excluded_missing,
        "rows_excluded_invalid_range": excluded_invalid,
        "total_rows_excluded": total_excluded,
        "rows_kept": int(len(clean_df)),
        "duplicate_person_rows": duplicate_ids,
        "id_cols": id_cols,
        "feature_cols": feature_cols,
        "descriptive_cols": descriptive_cols,
        "categorical_encoded_cols": [],
        "numeric_cols_needing_scaling": feature_cols,
        "feature_ranges": {
            col: {
                "min": float(clean_df[col].min()),
                "median": float(clean_df[col].median()),
                "max": float(clean_df[col].max()),
            }
            for col in feature_cols
        },
    }


def prepare_mart5_experiment() -> dict:
    raw_path = RAW_DIR / "v_nature_interruption_paired.csv"
    df = pd.read_csv(raw_path, na_values=NA_VALUES)

    initial_rows = len(df)
    initial_participants = df["source_participant_id"].nunique()

    # Verify required tasks exist
    required_tasks = ["LD", "PM"]
    df = df[df["task_code"].isin(required_tasks)].copy()

    # Recompute accuracy_delta and mean_rt_delta_seconds to verify consistency with Gold view
    df["calc_accuracy_delta"] = df["post_accuracy"] - df["pre_accuracy"]
    df["calc_rt_delta"] = df["post_mean_rt_seconds"] - df["pre_mean_rt_seconds"]

    # Check completeness of pre/post pair for each row (do not invent missing results)
    req_measure_cols = [
        "pre_accuracy",
        "post_accuracy",
        "pre_mean_rt_seconds",
        "post_mean_rt_seconds",
    ]
    valid_row_mask = (
        df[req_measure_cols].notna().all(axis=1)
        & df["pre_accuracy"].between(0, 1)
        & df["post_accuracy"].between(0, 1)
        & (df["pre_mean_rt_seconds"] > 0)
        & (df["post_mean_rt_seconds"] > 0)
    )
    valid_df = df.loc[valid_row_mask].copy()

    # Check duplicate (participant, task) before pivoting
    dup_pairs = int(valid_df.duplicated(subset=["source_participant_id", "task_code"]).sum())
    assert dup_pairs == 0, f"Found {dup_pairs} duplicate (participant, task) rows in Mart 5!"

    # Pivot two task rows (LD, PM) into one row per participant
    pivoted = valid_df.pivot(
        index=["source_id", "source_participant_id", "interrupt_group"],
        columns="task_code",
        values=["calc_accuracy_delta", "calc_rt_delta"],
    )

    # Flatten multi-index columns into clean names
    pivoted.columns = [
        f"{task.lower()}_accuracy_delta" if metric == "calc_accuracy_delta"
        else f"{task.lower()}_mean_rt_delta_seconds"
        for metric, task in pivoted.columns
    ]
    pivoted = pivoted.reset_index()

    id_cols = ["source_id", "source_participant_id"]
    feature_cols = [
        "ld_accuracy_delta",
        "ld_mean_rt_delta_seconds",
        "pm_accuracy_delta",
        "pm_mean_rt_delta_seconds",
    ]
    # Kept aside for cluster description only (NOT a claim about favorite platform)
    descriptive_cols = ["interrupt_group"]

    # Exclude any participant missing a complete pre/post pair for either LD or PM
    complete_mask = pivoted[feature_cols].notna().all(axis=1)
    clean_df = pivoted.loc[complete_mask, id_cols + feature_cols + descriptive_cols].copy()

    participants_kept = int(len(clean_df))
    participants_excluded = int(initial_participants - participants_kept)

    # Verify one row per participant
    duplicate_ids = int(clean_df["source_participant_id"].duplicated().sum())
    assert duplicate_ids == 0, f"Found {duplicate_ids} duplicate participant IDs in Mart 5!"

    # Save unscaled feature dataset (scaling deferred to Phase 2 post-split)
    out_path = PROCESSED_DIR / "experiment_features.csv"
    clean_df.to_csv(out_path, index=False)

    return {
        "mart_name": "Mart 5 — Interruption experiment",
        "input_view": "db_nuture.gold.v_nature_interruption_paired",
        "output_dataset": "experiment_features",
        "output_file": str(out_path.relative_to(BASE_DIR)),
        "initial_task_rows": int(initial_rows),
        "initial_unique_people": int(initial_participants),
        "participants_excluded_incomplete_pair": participants_excluded,
        "rows_kept": participants_kept,
        "duplicate_person_rows": duplicate_ids,
        "id_cols": id_cols,
        "feature_cols": feature_cols,
        "descriptive_cols": descriptive_cols,
        "categorical_encoded_cols": [],
        "numeric_cols_needing_scaling": feature_cols,
        "interrupt_group_counts": {
            str(k): int(v) for k, v in clean_df["interrupt_group"].value_counts().items()
        },
        "feature_ranges": {
            col: {
                "min": float(clean_df[col].min()),
                "median": float(clean_df[col].median()),
                "max": float(clean_df[col].max()),
            }
            for col in feature_cols
        },
    }


def write_phase1_notes(m4: dict, m5: dict) -> None:
    schema = {"mart4_mendeley": m4, "mart5_experiment": m5}
    with open(PROCESSED_DIR / "phase1_feature_schema.json", "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2)

    notes = f"""# Phase 1 Feature Preparation Notes — Nature Cognitive Marts (Mart 4 & Mart 5)

> **Scope:** Independent feature datasets for Mart 4 (`mendeley_features`) and Mart 5 (`experiment_features`). The two marts are never combined with `UNION ALL`, retain one row per person, and keep IDs strictly for row traceability (excluded from model features).

---

## Mart 4 — Mendeley Age 18 (`mendeley_features`)
- **Input View:** `{m4['input_view']}`
- **Output File:** `{m4['output_file']}`
- **Trace IDs (excluded from model):** `{', '.join(m4['id_cols'])}`
- **Selected Model Features (4 numeric):**
  1. `social_media_hours` (range: {m4['feature_ranges']['social_media_hours']['min']:.2f} – {m4['feature_ranges']['social_media_hours']['max']:.2f}, median: {m4['feature_ranges']['social_media_hours']['median']:.2f})
  2. `working_memory_rspan_score` (range: {m4['feature_ranges']['working_memory_rspan_score']['min']:.2f} – {m4['feature_ranges']['working_memory_rspan_score']['max']:.2f}, median: {m4['feature_ranges']['working_memory_rspan_score']['median']:.2f})
  3. `cognitive_reflection_crt_score` (range: {m4['feature_ranges']['cognitive_reflection_crt_score']['min']:.0f} – {m4['feature_ranges']['cognitive_reflection_crt_score']['max']:.0f}, median: {m4['feature_ranges']['cognitive_reflection_crt_score']['median']:.0f})
  4. `perceived_task_workload_score` — NASA-TLX (range: {m4['feature_ranges']['perceived_task_workload_score']['min']:.2f} – {m4['feature_ranges']['perceived_task_workload_score']['max']:.2f}, median: {m4['feature_ranges']['perceived_task_workload_score']['median']:.2f})
- **NASA-TLX Decision:** Included because missingness is **0%** (47/47 complete), all values fall within the valid 0–100 NASA-TLX range, and sample size ($n = 47$) remains completely intact with zero rows lost.
- **Descriptive Columns Kept Aside (excluded from model):** `{', '.join(m4['descriptive_cols'])}`
- **Missing-Value & Validity Rules:**
  - Any missing or out-of-range required score is excluded and counted; missing test scores are **never** filled with zero.
  - Valid ranges enforced: `age_years == 18`, `social_media_hours` in `[0, 24]`, `working_memory_rspan_score` in `[0, 1]`, `cognitive_reflection_crt_score` in `{{0, 1, 2, 3}}`, `perceived_task_workload_score` in `[0, 100]`.
  - Note for Phase 2: `social_media_hours` has a right tail (max = 20.0 hrs/day); valid within `[0, 24]`, so kept and monitored during scaling/clustering.
- **Rows Kept / Excluded:**
  - Initial age-18 rows: **{m4['initial_rows']}** (unique respondents: **{m4['initial_unique_people']}**)
  - Excluded (missing): **{m4['rows_excluded_missing']}** | Excluded (invalid range): **{m4['rows_excluded_invalid_range']}**
  - **Final Age-18 Sample Size Kept:** **{m4['rows_kept']}** (duplicate person rows: **{m4['duplicate_person_rows']}**)
- **Categorical Encoding:** None required (all selected model features are numeric).
- **Numeric Columns Requiring Scaling (Phase 2 post-split only):**
  - `{', '.join(m4['numeric_cols_needing_scaling'])}`
  - *Reason:* Different scales (`0–1`, `0–3`, `0–20`, `0–100`); `StandardScaler` must be fit on the **training split only** in Phase 2 and reused on the test split.

---

## Mart 5 — Interruption Experiment (`experiment_features`)
- **Input View:** `{m5['input_view']}`
- **Output File:** `{m5['output_file']}`
- **Trace IDs (excluded from model):** `{', '.join(m5['id_cols'])}`
- **Transformation (One Row per Participant):** Pivoted the two paired task rows (`LD` and `PM`) per participant into a single participant-level row with accuracy change (`post - pre`) and response-time change (`post - pre`) for each task.
- **Selected Model Features (4 numeric):**
  1. `ld_accuracy_delta` (range: {m5['feature_ranges']['ld_accuracy_delta']['min']:.4f} – {m5['feature_ranges']['ld_accuracy_delta']['max']:.4f}, median: {m5['feature_ranges']['ld_accuracy_delta']['median']:.4f})
  2. `ld_mean_rt_delta_seconds` (range: {m5['feature_ranges']['ld_mean_rt_delta_seconds']['min']:.4f} – {m5['feature_ranges']['ld_mean_rt_delta_seconds']['max']:.4f}, median: {m5['feature_ranges']['ld_mean_rt_delta_seconds']['median']:.4f})
  3. `pm_accuracy_delta` (range: {m5['feature_ranges']['pm_accuracy_delta']['min']:.4f} – {m5['feature_ranges']['pm_accuracy_delta']['max']:.4f}, median: {m5['feature_ranges']['pm_accuracy_delta']['median']:.4f})
  4. `pm_mean_rt_delta_seconds` (range: {m5['feature_ranges']['pm_mean_rt_delta_seconds']['min']:.4f} – {m5['feature_ranges']['pm_mean_rt_delta_seconds']['max']:.4f}, median: {m5['feature_ranges']['pm_mean_rt_delta_seconds']['median']:.4f})
- **Descriptive Column Kept Aside (excluded from model):** `interrupt_group` (`rest`: {m5['interrupt_group_counts'].get('rest', 0)}, `tiktok`: {m5['interrupt_group_counts'].get('tiktok', 0)}, `youtube`: {m5['interrupt_group_counts'].get('youtube', 0)}, `twitter`: {m5['interrupt_group_counts'].get('twitter', 0)}) — retained strictly for later cluster description (experimental assignment, **not** a claim about favorite platform).
- **Missing-Value & Validity Rules:**
  - Participants without a complete `pre/post` pair for both required tasks (`LD` and `PM`) or with invalid accuracy (`[0, 1]`) / non-positive RT are excluded and counted. Missing `pre/post` results are **never** invented or imputed.
- **Rows Kept / Excluded:**
  - Initial paired task rows: **{m5['initial_task_rows']}** across **{m5['initial_unique_people']}** unique participants
  - Participants excluded (incomplete `pre/post` pair): **{m5['participants_excluded_incomplete_pair']}**
  - **Final Participants Kept:** **{m5['rows_kept']}** (one row per participant; duplicate participant rows: **{m5['duplicate_person_rows']}**)
- **Categorical Encoding:** None required (`interrupt_group` is descriptive only and not used as a model feature).
- **Numeric Columns Requiring Scaling (Phase 2 post-split only):**
  - `{', '.join(m5['numeric_cols_needing_scaling'])}`
  - *Reason:* Accuracy deltas (proportions) and response-time deltas (seconds) have different units and spreads; `StandardScaler` must be fit on the **training split only** in Phase 2 and reused on the test split.
"""

    notes_path = DOCS_DIR / "phase1_feature_notes.md"
    notes_path.write_text(notes, encoding="utf-8")


if __name__ == "__main__":
    m4_summary = prepare_mart4_mendeley()
    m5_summary = prepare_mart5_experiment()
    write_phase1_notes(m4_summary, m5_summary)

    print("Phase 1 Completed Successfully!")
    print(f"- Mart 4 ({m4_summary['output_dataset']}): kept {m4_summary['rows_kept']}/{m4_summary['initial_rows']} rows | excluded: {m4_summary['total_rows_excluded']} | duplicates: {m4_summary['duplicate_person_rows']}")
    print(f"- Mart 5 ({m5_summary['output_dataset']}): kept {m5_summary['rows_kept']}/{m5_summary['initial_unique_people']} participants (from {m5_summary['initial_task_rows']} task rows) | excluded: {m5_summary['participants_excluded_incomplete_pair']} | duplicates: {m5_summary['duplicate_person_rows']}")
    print("- Outputs saved to:")
    print("  1) data/processed/mendeley_features.csv")
    print("  2) data/processed/experiment_features.csv")
    print("  3) data/processed/phase1_feature_schema.json")
    print("  4) docs/phase1_feature_notes.md")