"""Aggregate V1 exploratory distributions; youths are deduplicated for Q7 counts."""

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).parents[1]
V1 = ROOT.parent / "converted/final-mart-V1.csv"
MODEL = ROOT / "backend/src/model/final_mart_prediction"


@st.cache_data
def load_eda(path, modified):
    if str(MODEL) not in sys.path:
        sys.path.insert(0, str(MODEL))
    from preprocessing.final_mart_v1 import load_final_mart
    _, frame, _ = load_final_mart(path)
    return frame


def render():
    st.subheader("Final mart V1 — interactive EDA")
    if not V1.is_file():
        st.info("Local final-mart-V1.csv is unavailable; the documented audit below is still visible.")
        return
    frame = load_eda(str(V1), V1.stat().st_mtime_ns)
    st.caption("Local CSV only. Independent source summaries are scenario-level matches, not observations of the same person.")
    country = st.selectbox("Country", ["All", *sorted(frame["country"].dropna().unique())], key="eda_country")
    ages = st.multiselect("Ages", sorted(frame["age_years"].unique()), default=sorted(frame["age_years"].unique()))
    selected = frame.loc[frame["age_years"].isin(ages)]
    if country != "All":
        selected = selected.loc[selected["country"] == country]
    youth = selected.drop_duplicates("fl579_youth_respondent_id")
    a, b, c = st.columns(3)
    a.metric("Scenario rows", f"{len(selected):,}")
    b.metric("Distinct youths", f"{len(youth):,}")
    c.metric("Fully matched rows", f"{int(selected[['parent_matched','ukhls_matched','mendeley_matched','interruption_matched']].eq(1).all(axis=1).sum()):,}")
    st.caption("Q7 uses one row per youth; 1/2 positive, 3 neutral, 4/5 negative. Missing Q7 is shown separately.")
    q7 = youth["youth_perceived_impact_ordinal"].map({1: "1 Very positive", 2: "2 Rather positive", 3: "3 Neutral", 4: "4 Rather negative", 5: "5 Very negative"}).fillna("Missing / other")
    st.bar_chart(q7.value_counts().sort_index(), x_label="Q7 response", y_label="Youths")
    if not youth.empty:
        st.bar_chart(youth["youth_social_media_hours"].round().value_counts().sort_index(), x_label="School-day social-media hours (rounded)", y_label="Youths")
    missing = selected.isna().sum()
    st.dataframe(missing[missing > 0].rename("Missing scenario rows").to_frame(), use_container_width=True)
