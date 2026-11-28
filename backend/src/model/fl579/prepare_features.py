from pathlib import Path
import json
import numpy as np
import pandas as pd

DATA_DIR = Path(r"C:\Users\a\source\repos\MHMD-H\brain-Rot\data")
OUT_DIR = Path(r"C:\Users\a\source\repos\MHMD-H\brain-Rot\backend\src\model\fl579\outputs")
OUT_DIR.mkdir(parents=True, exist_ok=True)

YOUTH_FILE = DATA_DIR / "gold.v_eb_youth_16_18.csv.xls"
PARENT_FILE = DATA_DIR / "gold.v_eb_parent_reported.csv.xls"


def clean_str(series: pd.Series) -> pd.Series:
    return (
        series.astype("string")
        .str.strip()
        .replace({"": pd.NA, "nan": pd.NA, "None": pd.NA, "NULL": pd.NA, "null": pd.NA})
    )


def process_youth(path: Path) -> dict:
    raw = pd.read_csv(path, encoding="utf-8-sig", header=None, low_memory=False)
    total_rows = len(raw)

    df = pd.DataFrame({
        "row_idx": raw.index,
        "fact_id": raw[0],
        "participant_key": raw[1],
        "source_person_id": raw[3],
        "age_years": pd.to_numeric(raw[4], errors="coerce"),
        "social_media_minutes": pd.to_numeric(raw[22], errors="coerce"),
        "q6a_reason": clean_str(raw[31]),
        "q7_wellbeing_impact": clean_str(raw[26]),
    })

    # استبعاد الصفوف التي تفتقر لبيانات أساسية (العمر أو دقائق السوشيال ميديا)
    valid_age = df["age_years"].notna() & (df["age_years"] > 0)
    valid_minutes = df["social_media_minutes"].notna() & (df["social_media_minutes"] >= 0)

    excluded_missing_minutes = int((valid_age & ~valid_minutes).sum())
    excluded_missing_age = int((~valid_age).sum())

    kept = df[valid_age & valid_minutes].copy()
    kept["social_media_hours"] = kept["social_media_minutes"] / 60.0

    # قاعدة Q6a: الاحتفاظ بالقيم غير المجابة كفئة صريحة مستقلة ("Missing")
    q6a_rule = "Keep unanswered/missing Q6a as explicit category 'Missing' (one-hot encoded)"
    q6a_filled = kept["q6a_reason"].fillna("Missing")
    q6a_dummies = pd.get_dummies(q6a_filled, prefix="q6a", dtype=int)

    features_df = pd.concat(
        [
            kept[["fact_id", "participant_key", "source_person_id", "age_years", "social_media_hours"]],
            q6a_dummies,
        ],
        axis=1,
    )

    context_df = kept[["fact_id", "participant_key", "source_person_id", "q7_wellbeing_impact", "q6a_reason"]].copy()

    features_df.to_csv(OUT_DIR / "youth_features.csv", index=False, encoding="utf-8-sig")
    context_df.to_csv(OUT_DIR / "youth_context.csv", index=False, encoding="utf-8-sig")

    return {
        "mart": "FL579_youth",
        "raw_rows": total_rows,
        "excluded_missing_age": excluded_missing_age,
        "excluded_missing_or_invalid_minutes": excluded_missing_minutes,
        "final_rows": len(features_df),
        "q6a_rule": q6a_rule,
        "feature_columns": [c for c in features_df.columns if c not in ["fact_id", "participant_key", "source_person_id"]],
    }


def normalize_dx1(val):
    if pd.isna(val):
        return "Missing"
    s = str(val).strip()
    s_norm = s.replace("’", "'").lower()
    if "don't know" in s_norm or "dont know" in s_norm or s_norm == "dk":
        return "Dont_know"
    if s_norm.startswith("no"):
        return "No"
    if "regularly" in s_norm:
        return "Yes_regularly"
    if "occasionally" in s_norm:
        return "Yes_occasionally"
    if s_norm.startswith("yes"):
        return "Yes_other"
    return s.replace(" ", "_")


def process_parent(path: Path) -> dict:
    raw = pd.read_csv(path, encoding="utf-8-sig", header=None, low_memory=False)
    total_rows = len(raw)

    # ملاحظة: لا نستخدم Q8 (عمود 30/31) ولا Q10 (عمود 34/35) كما ورد في المواصفات
    df = pd.DataFrame({
        "row_idx": raw.index,
        "fact_id": raw[0],
        "participant_key": raw[1],
        "source_person_id": raw[3],
        "reported_child_age": pd.to_numeric(raw[4], errors="coerce"),
        "total_screen_minutes": pd.to_numeric(raw[18], errors="coerce"),
        "dx1_raw": clean_str(raw[21]),
        "parent_q6_wellbeing_impact": clean_str(raw[25]),
    })

    valid_age = df["reported_child_age"].notna() & (df["reported_child_age"] > 0)
    valid_screen = df["total_screen_minutes"].notna() & (df["total_screen_minutes"] >= 0)

    excluded_missing_age = int((~valid_age).sum())
    excluded_missing_screen = int((valid_age & ~valid_screen).sum())

    kept = df[valid_age & valid_screen].copy()
    kept["total_screen_hours"] = kept["total_screen_minutes"] / 60.0

    # قاعدة DX1: فصل "Don't know" عن "No" تماماً
    dx1_clean = kept["dx1_raw"].apply(normalize_dx1)
    dx1_dummies = pd.get_dummies(dx1_clean, prefix="dx1", dtype=int)

    features_df = pd.concat(
        [
            kept[["fact_id", "participant_key", "source_person_id", "reported_child_age", "total_screen_hours"]],
            dx1_dummies,
        ],
        axis=1,
    )

    context_df = kept[
        ["fact_id", "participant_key", "source_person_id", "parent_q6_wellbeing_impact", "dx1_raw"]
    ].copy()

    features_df.to_csv(OUT_DIR / "parent_features.csv", index=False, encoding="utf-8-sig")
    context_df.to_csv(OUT_DIR / "parent_context.csv", index=False, encoding="utf-8-sig")

    return {
        "mart": "FL579_parent",
        "raw_rows": total_rows,
        "excluded_missing_age": excluded_missing_age,
        "excluded_missing_or_invalid_total_screen_minutes": excluded_missing_screen,
        "final_rows": len(features_df),
        "dx1_rule": "Separate category for 'Don't know' (never merged with 'No'); Q8 and Q10 excluded",
        "feature_columns": [c for c in features_df.columns if c not in ["fact_id", "participant_key", "source_person_id"]],
    }


if __name__ == "__main__":
    summary = {
        "youth": process_youth(YOUTH_FILE),
        "parent": process_parent(PARENT_FILE),
    }
    report_path = OUT_DIR / "feature_prep_report.json"
    report_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
