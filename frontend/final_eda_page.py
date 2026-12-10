"""Aggregate V1 exploratory distributions; youths are deduplicated for Q7 counts."""

import sys
from pathlib import Path

import altair as alt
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
    left, right = st.columns(2)
    with left:
        q7_counts = q7.value_counts().rename_axis("Q7").reset_index(name="Youths")
        chart = alt.Chart(q7_counts).mark_bar(cornerRadiusEnd=4, color="#087f8c").encode(
            y=alt.Y("Q7:N", sort=["1 Very positive", "2 Rather positive", "3 Neutral",
                                    "4 Rather negative", "5 Very negative", "Missing / other"], title=None),
            x=alt.X("Youths:Q", title="Distinct youths"), tooltip=["Q7", "Youths"])
        st.altair_chart(chart.properties(height=290, title="Perceived social-media impact"), width="stretch")
    with right:
        hours = youth[["youth_social_media_hours"]].rename(columns={"youth_social_media_hours": "Hours"})
        hist = alt.Chart(hours).mark_bar(color="#62a8a9").encode(
            x=alt.X("Hours:Q", bin=alt.Bin(maxbins=24), title="School-day social-media hours"),
            y=alt.Y("count():Q", title="Distinct youths"),
            tooltip=[alt.Tooltip("Hours:Q", bin=alt.Bin(maxbins=24)), alt.Tooltip("count():Q")])
        st.altair_chart(hist.properties(height=290, title="Usage duration"), width="stretch")
    missing = selected.isna().sum()
    with st.expander("Missing values by column"):
        st.dataframe(missing[missing > 0].rename("Missing scenario rows").to_frame(), width="stretch")
