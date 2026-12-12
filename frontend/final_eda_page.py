"""Interactive V2 EDA with explicit respondent/scenario denominators."""
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from current_run import MODEL_ROOT, RunUnavailable, load_run

HOURS = {
    "youth_social_media_hours": "Social media - school day",
    "youth_study_hours_school_day": "Study - school day",
    "youth_messaging_hours_school_day": "Messaging - school day",
    "youth_video_hours_school_day": "Video / TV / streaming - school day",
    "youth_gaming_hours_school_day": "Gaming - school day",
    "youth_total_screen_hours_school_day": "Total screen - school day",
    "youth_total_screen_hours_weekend": "Total screen - typical weekend day",
    "youth_screen_weekend_minus_schoolday_hours": "Weekend minus school-day screen hours",
}


@st.cache_data
def load_eda(path, modified):
    if str(MODEL_ROOT) not in sys.path:
        sys.path.insert(0, str(MODEL_ROOT))
    from preprocessing.validation import load_v2
    from preprocessing.cohort import add_linkage
    return add_linkage(load_v2(path)[1])


def render():
    st.subheader("Final mart V2 - interactive EDA")
    try:
        audit = load_run()
        source = Path(audit["input_path"])
        frame = load_eda(str(source), source.stat().st_mtime_ns)
    except (OSError, ValueError, RunUnavailable) as exc:
        st.info(f"Current V2 data is unavailable: {exc}"); return
    st.caption("Complete 62-column local export. Descriptive EDA retains neutral and missing Q7; supervised training excludes them.")
    a, b, c = st.columns(3)
    with a:
        country = st.selectbox("Country", ["All", *sorted(frame.country.dropna().unique())], key="eda_country")
    with b:
        ages = st.multiselect("Ages", sorted(frame.age_years.unique()), default=sorted(frame.age_years.unique()))
    with c:
        linkage = st.selectbox("Source linkage coverage", ["All", "Complete", "Incomplete"])
    selected = frame.loc[frame.age_years.isin(ages)]
    if country != "All": selected = selected.loc[selected.country.eq(country)]
    if linkage != "All": selected = selected.loc[selected._fully_matched.eq(linkage == "Complete")]
    if selected.empty:
        st.info("No rows match these filters."); return
    youth = selected.drop_duplicates("fl579_youth_respondent_id")
    a, b, c, d = st.columns(4)
    a.metric("Scenario rows", f"{len(selected):,}")
    b.metric("Distinct youths", f"{len(youth):,}")
    c.metric("Mean rows per youth", f"{len(selected) / len(youth):.2f}")
    d.metric("Youths with repeated rows", f"{selected.groupby('fl579_youth_respondent_id').size().gt(1).sum():,}")
    grain = st.radio("Chart denominator", ["Distinct youths", "Scenario rows"], horizontal=True, key="eda_grain")
    data = youth if grain == "Distinct youths" else selected
    st.caption(f"Charts below count {grain.lower()}. Linkage filters describe coverage, not separate training experiments. Independent source groups are not the same individuals.")
    q7 = data.youth_perceived_impact_ordinal.map({1: "1 Very positive", 2: "2 Rather positive", 3: "3 Neutral",
                                                 4: "4 Rather negative", 5: "5 Very negative"}).fillna("Missing / other")
    left, right = st.columns(2)
    with left:
        counts = q7.value_counts().rename_axis("Q7").reset_index(name="Count")
        chart = alt.Chart(counts).mark_bar(cornerRadiusEnd=4, color="#087f8c").encode(
            y=alt.Y("Q7:N", sort=["1 Very positive", "2 Rather positive", "3 Neutral", "4 Rather negative", "5 Very negative", "Missing / other"], title=None),
            x=alt.X("Count:Q", title=grain), tooltip=["Q7", "Count"])
        st.altair_chart(chart.properties(height=280, title="Perceived social-media impact"), width="stretch")
    with right:
        col = st.selectbox("Usage measure", list(HOURS), format_func=HOURS.get)
        chart = alt.Chart(data[[col]].rename(columns={col: "Hours"})).mark_bar(color="#62a8a9").encode(
            x=alt.X("Hours:Q", bin=alt.Bin(maxbins=24), title=HOURS[col]),
            y=alt.Y("count():Q", title=grain), tooltip=[alt.Tooltip("Hours:Q", bin=alt.Bin(maxbins=24)), alt.Tooltip("count():Q")])
        st.altair_chart(chart.properties(height=280, title="Usage distribution"), width="stretch")
    st.caption("Activities may overlap; their sum is not unique total screen time. Negative weekend differences are valid signed values.")
    st.subheader("Social-media duration and perceived impact")
    bands = pd.cut(data.youth_social_media_hours, [-.001, 1, 3, 5, 24.0001],
                   labels=["0-<1", "1-<3", "3-<5", "5-24"], right=False)
    joint = pd.crosstab(bands.rename("Hours band"), q7).rename_axis(columns="Q7")
    long = joint.reset_index().melt(id_vars="Hours band", var_name="Q7", value_name="Count")
    long["Share"] = long.Count / long.groupby("Hours band", observed=True).Count.transform("sum")
    joint_chart = alt.Chart(long).mark_bar().encode(
        x=alt.X("Hours band:N", sort=["0-<1", "1-<3", "3-<5", "5-24"], title="School-day social-media hours"),
        y=alt.Y("Share:Q", axis=alt.Axis(format="%"), title="Within-band share"),
        color=alt.Color("Q7:N", title="Perceived impact"),
        tooltip=["Hours band", "Q7", "Count", alt.Tooltip("Share:Q", format=".1%")])
    st.altair_chart(joint_chart.properties(height=270), width="stretch")
    st.caption(f"Uses the selected filters and {grain.lower()}; neutral/missing are retained. Descriptive association, not causation.")
    with st.expander("Repetition and linkage patterns"):
        counts = selected.groupby("fl579_youth_respondent_id").size().value_counts().sort_index().rename_axis("Rows per youth").reset_index(name="Youths")
        st.dataframe(counts, hide_index=True)
        patterns = youth._linkage_pattern.value_counts().rename_axis("Linkage pattern").reset_index(name="Youths")
        st.caption("Bit order: parents, UKHLS, cognition, interruption.")
        st.dataframe(patterns, hide_index=True)
    with st.expander("Usage statistics and missingness"):
        st.dataframe(data[list(HOURS)].describe().T, width="stretch")
        missing = data.isna().sum().rename("Missing").to_frame()
        missing["Percent"] = 100 * missing.Missing / len(data)
        st.dataframe(missing.loc[missing.Missing.gt(0)], width="stretch")
