from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"
NA_VALUES = ["NULL", "null", "NA", "NaN", ""]

# ==========================================================
# 1) Inspect Mart 4 — Mendeley age 18
# ==========================================================
m4 = pd.read_csv(RAW_DIR / "v_nature_mendeley_memory_task_mart.csv", na_values=NA_VALUES)

print("=" * 70)
print("MART 4 — MENDELEY AGE 18")
print("=" * 70)
print(f"Total rows: {len(m4)} | Unique source_person_id: {m4['source_person_id'].nunique()}")
print(f"Duplicate source_person_id: {m4['source_person_id'].duplicated().sum()}")

m4_cols = [
    "age_years",
    "social_media_hours",
    "working_memory_rspan_score",
    "cognitive_reflection_crt_score",
    "perceived_task_workload_score",
    "task_motivation_score",
    "media_multitasking_score",
]

print("\nMissing values per column:")
print(m4[m4_cols].isna().sum())

print("\nNumeric ranges (count, min, median, max):")
print(m4[m4_cols].describe().T[["count", "min", "50%", "max"]])

core3 = ["social_media_hours", "working_memory_rspan_score", "cognitive_reflection_crt_score"]
core4 = core3 + ["perceived_task_workload_score"]
print(f"\nComplete rows (3 core features): {m4[core3].dropna().shape[0]} / {len(m4)}")
print(f"Complete rows (3 core + NASA-TLX): {m4[core4].dropna().shape[0]} / {len(m4)}")

print("\nCheck extreme/unusual values in Mart 4:")
print("social_media_hours > 24 or < 0:", ((m4["social_media_hours"] > 24) | (m4["social_media_hours"] < 0)).sum())
print("Top 5 social_media_hours:", sorted(m4["social_media_hours"].dropna().tolist(), reverse=True)[:5])
print("Unique CRT values:", sorted(m4["cognitive_reflection_crt_score"].dropna().unique().tolist()))

# ==========================================================
# 2) Inspect Mart 5 — Interruption Paired
# ==========================================================
m5 = pd.read_csv(RAW_DIR / "v_nature_interruption_paired.csv", na_values=NA_VALUES)

print("\n" + "=" * 70)
print("MART 5 — INTERRUPTION PAIRED")
print("=" * 70)
print(f"Total rows: {len(m5)} | Unique participants: {m5['source_participant_id'].nunique()}")
print(f"Duplicate (participant, task): {m5.duplicated(subset=['source_participant_id', 'task_code']).sum()}")

print("\nTask code counts:")
print(m5["task_code"].value_counts(dropna=False))

print("\nInterrupt group counts (by unique participant):")
print(m5.drop_duplicates("source_participant_id")["interrupt_group"].value_counts(dropna=False))

tasks_per_person = m5.groupby("source_participant_id")["task_code"].nunique()
print("\nNumber of tasks per participant:")
print(tasks_per_person.value_counts())

m5_cols = [
    "pre_accuracy",
    "post_accuracy",
    "accuracy_delta",
    "pre_mean_rt_seconds",
    "post_mean_rt_seconds",
    "mean_rt_delta_seconds",
]
print("\nMissing values per column (Mart 5):")
print(m5[m5_cols].isna().sum())

print("\nNumeric ranges (count, min, median, max):")
print(m5[m5_cols].describe().T[["count", "min", "50%", "max"]])

missing_rows = m5[m5[m5_cols].isna().any(axis=1)]
print(f"\nRows with any missing accuracy/RT: {len(missing_rows)}")
if len(missing_rows) > 0:
    print(missing_rows[["source_participant_id", "interrupt_group", "task_code"] + m5_cols])