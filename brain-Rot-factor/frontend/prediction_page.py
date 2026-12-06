"""Aggregate-only presentation of Phase 10 Q7 predictive analysis."""

import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st


REPORT_PATH = (
    Path(__file__).parents[1]
    / "backend"
    / "src"
    / "model"
    / "final_mart_prediction"
    / "output"
    / "report.json"
)


def render():
    st.title("Wellbeing Prediction (Q7)")
    st.markdown(
        '<p class="lede">Compare baseline five-source mart features against enriched individual FL579 youth survey predictors (ZA9166).</p>',
        unsafe_allow_html=True,
    )
    if not REPORT_PATH.is_file():
        st.info(
            "No prediction report found yet. Run `python backend/src/model/final_mart_prediction/training.py "
            "--input <final-mart.csv> --raw-youth <ZA9166_youths_v1-0-0.csv>` then refresh."
        )
        return

    try:
        report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        st.error(f"Could not read prediction report: {exc}")
        return

    st.subheader("1. Original Phase 10 Baseline (`final-mart.csv` only, matched age 18)")
    base_rows = []
    for name, item in report.get("experiments", {}).items():
        m = item["test"]
        base_rows.append({
            "Experiment": name,
            "Test youths": m["evaluated_youth"],
            "Accuracy": round(m["accuracy"], 4),
            "Macro F1": round(m["macro_f1"], 4),
            "Ordered MAE": round(m["mae_ordered_codes"], 4),
            "Within-1 (±1)": round(m.get("within_1_accuracy", 0.0), 4),
        })
    if base_rows:
        st.dataframe(pd.DataFrame(base_rows), hide_index=True, use_container_width=True)

    comparisons = report.get("comparisons", {})
    enriched_keys = [
        ("matched_age18_enriched", "Matched Age-18 Cohort + ZA9166"),
        ("final_mart_all_youth_enriched", "All Final-Mart Youths (16–18) + ZA9166"),
        ("full_za9166_youth_enriched", "Full ZA9166 Youth Survey (13–18) + Mart Context"),
    ]
    available = [(k, label) for k, label in enriched_keys if k in comparisons]
    if not available:
        st.info("Run training with `--raw-youth ZA9166_youths_v1-0-0.csv` to populate enriched comparisons.")
        return

    st.subheader("2. Enriched Predictions (Final-Mart + Individual ZA9166 Features)")
    summary_rows = []
    for key, label in available:
        suite = comparisons[key]
        best_5 = max(suite["tasks"]["five_class"].items(), key=lambda kv: kv[1]["accuracy"])
        m3 = suite["tasks"]["three_class"]["soft_ensemble"]
        mn = suite["tasks"]["binary_negative_risk"]["soft_ensemble"]
        mp = suite["tasks"]["binary_polarity"]["soft_ensemble"]
        summary_rows.append({
            "Cohort": label,
            "Total Youths": suite["total_youth"],
            "5-Class Best": best_5[0],
            "5-Class Exact Acc": round(best_5[1]["accuracy"], 4),
            "5-Class Macro F1": round(best_5[1]["macro_f1"], 4),
            "5-Class Within-1 (±1)": round(best_5[1]["within_1_accuracy"], 4),
            "3-Class Acc": round(m3["accuracy"], 4),
            "Binary Neg-Risk Acc": round(mn["accuracy"], 4),
            "Binary Polarity Acc": round(mp["accuracy"], 4),
            "Binary Polarity AUC": round(mp.get("roc_auc", 0.0), 4),
        })
    summary_df = pd.DataFrame(summary_rows)
    st.dataframe(summary_df, hide_index=True, use_container_width=True)

    chosen_key = st.selectbox(
        "Inspect cohort details",
        [k for k, _ in available],
        format_func=lambda k: dict(available)[k],
    )
    suite = comparisons[chosen_key]
    five = pd.DataFrame([
        {
            "Algorithm": algo,
            "Accuracy": round(m["accuracy"], 4),
            "Macro F1": round(m["macro_f1"], 4),
            "Ordered MAE": round(m["mae_ordered_codes"], 4),
            "Within-1 (±1)": round(m["within_1_accuracy"], 4),
        }
        for algo, m in suite["tasks"]["five_class"].items()
    ])
    chart = alt.Chart(five).mark_bar(color="#087F8C", cornerRadiusEnd=4).encode(
        x=alt.X("Accuracy:Q", scale=alt.Scale(domain=[0, 1])),
        y=alt.Y("Algorithm:N", sort="-x"),
        tooltip=["Algorithm:N", "Accuracy:Q", "Macro F1:Q", "Ordered MAE:Q", "Within-1 (±1):Q"],
    ).properties(height=220)
    st.altair_chart(chart, use_container_width=True)
    st.dataframe(five, hide_index=True, use_container_width=True)
