"""Leakage-free feature engineering from raw FL579 youth survey responses (ZA9166)."""

from __future__ import annotations

import numpy as np
import pandas as pd


FORBIDDEN_RAW_FEATURES = {
    "studyno", "doi", "version", "edition", "survey", "uniqid", "serialid",
    "demcntry", "country", "isocntry", "q7", "final_mart_id",
    "fl579_youth_mart_id", "fl579_youth_respondent_id",
    "youth_perceived_impact_ordinal",
    "w1", "w87", "w5", "w6", "w7", "w9", "w11", "w14", "w94", "w102", "w103", "w100",
}

Q7_LABEL_MAP = {
    "1": 1, "very positive": 1,
    "2": 2, "rather positive": 2,
    "3": 3, "neither positive nor negative": 3,
    "4": 4, "rather negative": 4,
    "5": 5, "very negative": 5,
}

AGREE_MAP = {
    "1": 1.0, "totally agree": 1.0,
    "2": 2.0, "tend to agree": 2.0,
    "3": 3.0, "tend to disagree": 3.0,
    "4": 4.0, "totally disagree": 4.0,
}

Q5_MAP = {
    "1": 1.0, "very positive impact": 1.0,
    "2": 2.0, "rather positive impact": 2.0,
    "3": 3.0, "neither positive nor negative impact": 3.0,
    "4": 4.0, "rather negative impact": 4.0,
    "5": 5.0, "very negative impact": 5.0,
}

Q4_MAP = {
    "1": 3.0, "too much": 3.0,
    "2": 2.0, "about the right amount": 2.0,
    "3": 1.0, "too little": 1.0,
}

Q12_MAP = {
    "1": 1.0, "yes, definitely": 1.0,
    "2": 2.0, "yes, to some extent": 2.0,
    "3": 3.0, "no, not really": 3.0,
    "4": 4.0, "no, not at all": 4.0,
}

AGE_EXACT_MAP = {
    "1": 13.0, "13 years old": 13.0,
    "2": 14.0, "14 years old": 14.0,
    "3": 15.0, "15 years old": 15.0,
    "4": 16.0, "16 years old": 16.0,
    "5": 17.0, "17 years old": 17.0,
    "6": 18.0, "18 years old": 18.0,
}

START_AGE_MAP = {
    "1": 9.0, "before 10 years old": 9.0,
    **{str(age - 8): float(age) for age in range(10, 19)},
    **{f"{age} years old": float(age) for age in range(10, 19)},
}

BAND_R_MAP = {
    "less than 1 hour": 0.5,
    "1 to less than 3 hours": 2.0,
    "3 to less than 5 hours": 4.0,
    "5 and more hours": 6.0,
    "less than 2 hours": 1.0,
    "2 to less than 4 hours": 3.0,
    "4 to less than 6 hours": 5.0,
    "6 to less than 8 hours": 7.0,
    "8 to less than 10 hours": 9.0,
    "10 to less than 12 hours": 11.0,
    "12 and more hours": 13.0,
}

MART_CONTEXT_COLS = (
    "parent_avg_total_screen_hours",
    "parent_avg_perceived_impact_ordinal",
    "ukhls_avg_loneliness_score",
    "ukhls_avg_ghq_caseness_score",
    "mendeley_avg_crt_score",
    "mendeley_avg_rspan_score",
    "interruption_avg_post_rt_seconds",
    "interruption_avg_accuracy_delta",
    "parent_matched",
    "ukhls_matched",
    "mendeley_matched",
    "interruption_matched",
)


def parse_q7_series(values: pd.Series) -> pd.Series:
    """Parse raw Q7 labels or numeric codes into 1..5 ordinals (NaN for DK/missing/inap)."""
    def _parse(val):
        if pd.isna(val):
            return np.nan
        if isinstance(val, (int, float, np.integer, np.floating)):
            ival = int(val)
            return ival if ival in (1, 2, 3, 4, 5) and float(val) == ival else np.nan
        key = str(val).strip().lower()
        return Q7_LABEL_MAP.get(key, np.nan)

    return values.map(_parse).astype("float64")


def _map_normalized(series: pd.Series, mapping: dict[str, float]) -> pd.Series:
    return series.map(
        lambda v: np.nan if pd.isna(v) else mapping.get(str(v).strip().lower(), np.nan)
    ).astype("float64")


def _is_selected(series: pd.Series) -> pd.Series:
    return series.map(
        lambda v: 1.0 if (not pd.isna(v) and str(v).strip().lower() in ("1", "selected", "mentioned")) else 0.0
    ).astype("float64")


def _clean_cat(series: pd.Series, default: str = "Missing") -> pd.Series:
    out = series.fillna(default).astype(str).str.strip()
    return out.where(out != "", default)


def build_raw_youth_features(df: pd.DataFrame, include_mart_context: bool = True) -> tuple[pd.DataFrame, list[str], list[str], list[str]]:
    """Build deterministic numeric and categorical features from raw ZA9166 youth columns.

    Returns (features_df, numeric_cols, ohe_cat_cols, te_cat_cols).
    """
    feats: dict[str, pd.Series | np.ndarray] = {}

    # Core demographics & timing
    feats["age_num"] = _map_normalized(df["sd2"], AGE_EXACT_MAP) if "sd2" in df else pd.Series(np.nan, index=df.index)
    if "age_years" in df:
        feats["age_num"] = feats["age_num"].fillna(pd.to_numeric(df["age_years"], errors="coerce"))

    country_src = df["isocntry"] if "isocntry" in df else df.get("country", pd.Series("UNK", index=df.index))
    feats["country_code"] = _clean_cat(country_src, "UNK")
    feats["language"] = _clean_cat(df["language"], "UNK") if "language" in df else pd.Series("UNK", index=df.index)
    feats["region_d4a"] = _clean_cat(df["d4a"], "UNK") if "d4a" in df else pd.Series("UNK", index=df.index)
    feats["gender_raw"] = _clean_cat(df["sd1"], "Missing") if "sd1" in df else _clean_cat(df.get("gender_group", pd.Series("Missing", index=df.index)))
    feats["q6a"] = _clean_cat(df["q6a"]) if "q6a" in df else pd.Series("Missing", index=df.index)
    feats["q13a"] = _clean_cat(df["q13a"]) if "q13a" in df else pd.Series("Missing", index=df.index)
    feats["community_d7"] = _clean_cat(df["d7"]) if "d7" in df else pd.Series("Missing", index=df.index)
    feats["education_sd4"] = _clean_cat(df["sd4new"]) if "sd4new" in df else pd.Series("Missing", index=df.index)
    feats["hh_15plus_d8r"] = _clean_cat(df["d8_r"]) if "d8_r" in df else pd.Series("Missing", index=df.index)
    feats["hh_u15_d9r"] = _clean_cat(df["d9_r"]) if "d9_r" in df else pd.Series("Missing", index=df.index)

    # Ordered perceptions & adoption age
    feats["q5_ord"] = _map_normalized(df["q5"], Q5_MAP) if "q5" in df else pd.Series(np.nan, index=df.index)
    feats["q4_1_ord"] = _map_normalized(df["q4_1"], Q4_MAP) if "q4_1" in df else pd.Series(np.nan, index=df.index)
    feats["q4_2_ord"] = _map_normalized(df["q4_2"], Q4_MAP) if "q4_2" in df else pd.Series(np.nan, index=df.index)
    feats["dx1_start_age"] = _map_normalized(df["dx1"], START_AGE_MAP) if "dx1" in df else pd.Series(np.nan, index=df.index)
    feats["sd3_phone_age"] = _map_normalized(df["sd3"], START_AGE_MAP) if "sd3" in df else pd.Series(np.nan, index=df.index)
    feats["sm_years_active"] = feats["age_num"] - feats["dx1_start_age"]
    feats["phone_years_owned"] = feats["age_num"] - feats["sd3_phone_age"]

    for i in range(1, 6):
        col = f"q8_{i}"
        feats[f"{col}_ord"] = _map_normalized(df[col], AGREE_MAP) if col in df else pd.Series(np.nan, index=df.index)
    for i in range(1, 8):
        col = f"q9_{i}"
        feats[f"{col}_ord"] = _map_normalized(df[col], AGREE_MAP) if col in df else pd.Series(np.nan, index=df.index)
    for i in range(1, 5):
        col = f"q12_{i}"
        feats[f"{col}_ord"] = _map_normalized(df[col], Q12_MAP) if col in df else pd.Series(np.nan, index=df.index)

    # Screen & activity durations (hours)
    for prefix in ("q2_1", "q2_2", "q3_1", "q3_2", "q3_3", "q3_4", "q3_5"):
        hr_col, mn_col, r_col = f"{prefix}_hr", f"{prefix}_min", f"{prefix}_r"
        if hr_col in df:
            hr = pd.to_numeric(df[hr_col], errors="coerce")
            mn = pd.to_numeric(df[mn_col], errors="coerce").fillna(0.0) if mn_col in df else pd.Series(0.0, index=df.index)
            hr = hr.where(hr.between(0, 24))
            mn = mn.where(mn.between(0, 60), 0.0)
            feats[f"{prefix}_hours"] = (hr + mn / 60.0).clip(0.0, 24.0)
        else:
            feats[f"{prefix}_hours"] = pd.Series(np.nan, index=df.index)
        feats[f"{prefix}_band"] = _map_normalized(df[r_col], BAND_R_MAP) if r_col in df else pd.Series(np.nan, index=df.index)

    if "youth_social_media_hours" in df:
        feats["q3_2_hours"] = feats["q3_2_hours"].fillna(pd.to_numeric(df["youth_social_media_hours"], errors="coerce"))

    feats["sm_share_of_screen"] = feats["q3_2_hours"] / np.maximum(feats["q2_1_hours"].fillna(0.0), 0.25)
    feats["msg_share_of_screen"] = feats["q3_3_hours"] / np.maximum(feats["q2_1_hours"].fillna(0.0), 0.25)
    feats["passive_screen_hours"] = feats["q3_2_hours"].fillna(0.0) + feats["q3_4_hours"].fillna(0.0)
    feats["weekend_screen_delta"] = feats["q2_2_hours"] - feats["q2_1_hours"]
    feats["log_sm_hours"] = np.log1p(feats["q3_2_hours"].clip(lower=0.0))

    # Binary multi-select batteries
    battery_specs = (
        ("q1", 14),
        ("q6b", 10),
        ("q10", 13),
        ("q11", 11),
        ("q13b", 8),
    )
    for prefix, count in battery_specs:
        cols_present = []
        for idx in range(1, count + 1):
            col = f"{prefix}_{idx}"
            s = _is_selected(df[col]) if col in df else pd.Series(0.0, index=df.index)
            feats[col] = s
            cols_present.append(s)
        feats[f"{prefix}_selected_count"] = np.sum(cols_present, axis=0)

    # Polarity-aligned risk & protective indices (q1_5..q1_11 & q10_8..9 align positively with Q7)
    feats["q1_neg_risk_score"] = (
        feats["q1_5"] + feats["q1_6"] + feats["q1_7"] + feats["q1_8"]
        + feats["q1_9"] + feats["q1_10"] + feats["q1_11"] - feats["q1_13"]
    )
    feats["q10_risk_score"] = (
        feats["q10_2"] + feats["q10_3"] + feats["q10_5"] + feats["q10_7"]
        + feats["q10_8"] + feats["q10_9"] + feats["q10_10"]
    )

    # Categorical Likert views (preserves Don't know / Inap / Missing explicitly)
    likert_cat_cols = (
        "q5", "q4_1", "q4_2",
        "q8_1", "q8_2", "q8_3", "q8_4", "q8_5",
        "q9_1", "q9_2", "q9_3", "q9_4", "q9_5", "q9_6", "q9_7",
        "q12_1", "q12_2", "q12_3", "q12_4",
    )
    for col in likert_cat_cols:
        feats[f"{col}_cat"] = _clean_cat(df[col]) if col in df else pd.Series("Missing", index=df.index)

    if include_mart_context:
        for col in MART_CONTEXT_COLS:
            if col in df:
                feats[col] = pd.to_numeric(df[col], errors="coerce")

    out = pd.DataFrame(feats, index=df.index)

    # Composite attitude summaries
    out["q8_mean"] = out[[f"q8_{i}_ord" for i in range(1, 6)]].mean(axis=1)
    out["q8_min"] = out[[f"q8_{i}_ord" for i in range(1, 6)]].min(axis=1)
    out["q8_max"] = out[[f"q8_{i}_ord" for i in range(1, 6)]].max(axis=1)
    out["q12_mean"] = out[[f"q12_{i}_ord" for i in range(1, 5)]].mean(axis=1)
    out["q9_polarity_score"] = (
        out["q9_5_ord"] - out["q9_2_ord"] - out["q9_4_ord"] - out["q9_6_ord"]
    ) / 4.0
    out["q5_x_q8_mean"] = out["q5_ord"] * out["q8_mean"]
    out["q5_minus_q8_mean"] = out["q5_ord"] - out["q8_mean"]

    # Safety assertion: ensure no forbidden ID, target, or weight slipped in
    overlap = set(out.columns) & FORBIDDEN_RAW_FEATURES
    if overlap:
        raise AssertionError(f"Forbidden features detected in raw feature matrix: {sorted(overlap)}")

    te_cat_cols = ["country_code", "region_d4a", "language", "q6a"]
    ohe_cat_cols = [
        "gender_raw", "q13a", "community_d7", "education_sd4", "hh_15plus_d8r", "hh_u15_d9r",
        *[f"{col}_cat" for col in likert_cat_cols],
    ]
    all_cat = set(te_cat_cols) | set(ohe_cat_cols)
    num_cols = [col for col in out.columns if col not in all_cat]
    return out, num_cols, ohe_cat_cols, te_cat_cols
