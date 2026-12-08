"""Interactive aggregate view of the three current V1 K-Means experiments."""

import json
import hashlib
from pathlib import Path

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
    st.dataframe(pd.DataFrame(experiment["grid"]), hide_index=True, use_container_width=True)
    clusters = pd.DataFrame(experiment["clusters"])
    st.bar_chart(clusters.set_index("id")["rows"], x_label="Cluster ID", y_label="Scenario rows")
    cluster_id = st.selectbox("Cluster profile", clusters["id"].tolist())
    profile = next(item for item in experiment["clusters"] if item["id"] == cluster_id)
    st.json(profile, expanded=True)
    st.caption("Q7 counts and matched share describe each cluster. The K=2 run includes match flags as features; its two clusters are not predefined ground-truth labels.")
