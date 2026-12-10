"""Interactive aggregate view of the three current V1 K-Means experiments."""

import json
import hashlib
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

REPORT = Path(__file__).parents[1] / "backend/src/model/youth_clustering/output/final_v1/report.json"
NAMES = {"all_rows_baseline": "All scenario rows · baseline",
         "linked_vs_unlinked_k2": "Linked versus unlinked · K=2",
         "priority2_integrated": "Fully linked · Priority 2 integrated"}


def render():
    st.title("Youth clusters · Final mart V1")
    if not REPORT.is_file():
        st.info("Run backend/src/model/youth_clustering/final_v1_kmeans.py to generate the V1 cluster profiles.")
        return
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    source = Path(report["source_file"])
    if source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest() != report["source_sha256"]:
        st.warning("The local V1 CSV changed after clustering; rerun final_v1_kmeans.py.")
        return
    selected = st.selectbox("Experiment", list(NAMES), format_func=NAMES.get)
    experiment = report["experiments"].get(selected)
    if not experiment:
        st.info("This experiment has not finished yet.")
        return
    a, b, c = st.columns(3)
    a.metric("Scenario rows", f"{experiment['rows']:,}")
    b.metric("Distinct youths", f"{experiment['distinct_youth']:,}")
    c.metric("Selected K", experiment["selected_k"])
    st.caption("Source: final-mart-V1.csv. K-Means is descriptive; cluster numbers do not identify people or prove an effect. Repeated rows are counted as scenarios.")
    clusters = pd.DataFrame(experiment["clusters"])
    clusters["Cluster"] = clusters["id"].map(lambda value: f"Cluster {value}")
    colors = alt.Scale(scheme="tealblues")
    left, right = st.columns(2)
    with left:
        chart = alt.Chart(clusters).mark_bar(cornerRadiusEnd=5).encode(
            x=alt.X("rows:Q", title="Scenario rows"),
            y=alt.Y("Cluster:N", sort="ascending", title=None),
            color=alt.Color("Cluster:N", scale=colors, legend=None),
            tooltip=["Cluster", "rows", "distinct_youth"])
        st.altair_chart(chart.properties(height=max(210, 38 * len(clusters)), title="Cluster size"), width="stretch")
    with right:
        chart = alt.Chart(clusters).mark_bar(cornerRadiusEnd=5).encode(
            x=alt.X("mean_youth_hours:Q", title="School-day social-media hours"),
            y=alt.Y("Cluster:N", sort="ascending", title=None),
            color=alt.Color("Cluster:N", scale=colors, legend=None),
            tooltip=["Cluster", alt.Tooltip("mean_youth_hours:Q", format=".2f"),
                     alt.Tooltip("linked_row_pct:Q", format=".1f")])
        st.altair_chart(chart.properties(height=max(210, 38 * len(clusters)), title="Mean youth hours"), width="stretch")
    q7_names = {"1": "Very positive", "2": "Rather positive", "3": "Neutral",
                "4": "Rather negative", "5": "Very negative", "missing": "Missing / other"}
    q7_rows = [{"Cluster": f"Cluster {item['id']}", "Q7": q7_names.get(code, code), "Youths": count}
               for item in experiment["clusters"] for code, count in item["q7_unique_youth_counts"].items()]
    q7 = alt.Chart(pd.DataFrame(q7_rows)).mark_bar().encode(
        x=alt.X("sum(Youths):Q", stack="normalize", axis=alt.Axis(format="%"), title="Share within cluster"),
        y=alt.Y("Cluster:N", sort="ascending", title=None),
        color=alt.Color("Q7:N", sort=list(q7_names.values()),
                        scale=alt.Scale(domain=list(q7_names.values()),
                                        range=["#067d78", "#6aafa7", "#b3c3cc", "#e3a481", "#b95e58", "#dee4e8"])),
        tooltip=["Cluster", "Q7", "Youths"])
    st.altair_chart(q7.properties(height=max(190, 38 * len(clusters)),
                               title="Q7 mix — one response per youth in each cluster"), width="stretch")
    st.caption("A youth can appear in multiple clusters when their scenario rows differ. These Q7 proportions are descriptive, not model accuracy.")
    cluster_id = st.selectbox("Cluster profile", clusters["id"].tolist())
    profile = next(item for item in experiment["clusters"] if item["id"] == cluster_id)
    x, y, z = st.columns(3)
    x.metric("Distinct youths", f"{profile['distinct_youth']:,}")
    y.metric("Fully linked rows", f"{profile['linked_row_pct']:.1f}%")
    z.metric("Mean youth hours", f"{profile['mean_youth_hours']:.2f}")
    with st.expander("Feature selection and K search"):
        st.write(", ".join(f"`{name}`" for name in experiment["features"]))
        st.dataframe(pd.DataFrame(experiment["grid"]), hide_index=True, width="stretch")
    st.caption("Q7 counts and matched share describe each cluster. The K=2 run includes match flags as features; its two clusters are not predefined ground-truth labels.")
