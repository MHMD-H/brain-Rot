"""Brain Rot Insights — research-facing Streamlit explorer."""

from pathlib import Path

import streamlit as st

from catalog import MARTS
from final_cluster_page import render as render_clusters
from final_eda_page import render as render_final_eda
from model_page import render as render_models, safe_summary
from data_service import DataUnavailable, aggregates, countries, youth_duration_q7_distribution
from llm_service import LocalModelUnavailable, evidence, generate_answer


st.set_page_config(page_title="Brain Rot Insights", layout="wide", initial_sidebar_state="collapsed")
st.markdown(f"<style>{(Path(__file__).parent / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

if "mart" not in st.session_state:
    st.session_state.mart = "youth"
if "page" not in st.session_state:
    st.session_state.page = "Mart Overview"
if st.session_state.page not in ("Mart Overview", "EDA Report", "Ask the Analysis", "Youth Clusters", "Machine Learning"):
    st.session_state.page = "Mart Overview"


def banner(mart):
    brand_col, mart_col = st.columns([2, 1], vertical_alignment="bottom")
    with brand_col:
        st.markdown('<div class="brand">Brain Rot <span>Insights</span></div><div class="brand-subtitle">Research evidence across five independent data marts</div>', unsafe_allow_html=True)
    with mart_col:
        if st.session_state.page == "Youth Clusters":
            st.caption("FL579 youth · ages 16–18")
        else:
            st.selectbox("Selected data mart", list(MARTS), format_func=lambda key: MARTS[key].title, key="mart")
    st.radio("Explore", ["Mart Overview", "EDA Report", "Ask the Analysis", "Youth Clusters", "Machine Learning"], horizontal=True,
             key="page", label_visibility="collapsed")
    selected = MARTS[st.session_state.mart]
    if st.session_state.page in ("Youth Clusters", "Machine Learning"):
        st.markdown('<div class="source-line">Model source: <strong>final-mart-V1.csv</strong> &nbsp; | &nbsp; Scenario rows are grouped by youth for supervised evaluation.</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="source-line">Selected source: <strong>{selected.source}</strong> &nbsp; | &nbsp; Gold view: <code>{selected.database}.{selected.view}</code></div>', unsafe_allow_html=True)


def heading(title, subtitle):
    st.title(title)
    st.markdown(f'<p class="lede">{subtitle}</p>', unsafe_allow_html=True)


def note(mart):
    with st.container(border=True):
        st.subheader("Read the measures")
        st.markdown("**Measures**")
        for measure in mart.measures:
            st.markdown(f"- {measure}")
        st.markdown("**What these results cannot show**")
        for caveat in mart.limitations:
            st.markdown(f"- {caveat}")


def overview(mart):
    heading("Mart Overview", "Start with the research question, then inspect a verified measure.")
    st.markdown(f'<div class="question">{mart.question}</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="meta-strip">'
        f'<div class="meta-item"><span class="meta-label">Population</span><span class="meta-value">{mart.population}</span></div>'
        f'<div class="meta-item"><span class="meta-label">Age scope</span><span class="meta-value">{mart.age}</span></div>'
        f'<div class="meta-item"><span class="meta-label">Row grain</span><span class="meta-value">{mart.grain}</span></div>'
        '</div>', unsafe_allow_html=True,
    )
    results_col, definitions_col = st.columns([1.5, 1], gap="large")
    with results_col:
        st.subheader("Verified Gold results")
        chart = st.selectbox("Measure to explore", list(mart.charts), key=f"chart_{mart.key}")
        country = None
        if mart.key in ("youth", "parent"):
            try:
                with st.spinner("Loading available countries…"):
                    options = countries(mart.key)
                country = st.selectbox("Country", ["All countries", *options], key=f"country_{mart.key}")
                country = None if country == "All countries" else country
            except DataUnavailable:
                st.caption("Country filtering will be available when validated Gold data is connected.")
        try:
            with st.spinner("Loading aggregate results…"):
                rows, label = aggregates(mart.key, chart, country)
            if not rows:
                st.info("No aggregate rows match this selection. Try another measure or country.")
            else:
                import pandas as pd
                frame = pd.DataFrame(rows)
                valid = frame[frame["measured_count"] > 0].dropna(subset=["mean"])
                st.metric("Rows in selected groups", f"{frame['row_count'].sum():,}", help="Unweighted rows in the selected Gold view and country. For the experiment, these are aggregate group × task rows, not participants.")
                if valid.empty:
                    st.info("The selected measure has no non-null values for these groups.")
                else:
                    st.bar_chart(valid.set_index("category")["mean"], x_label="Group", y_label=label,
                                 color="#087F8C", use_container_width=True)
                    st.dataframe(valid.rename(columns={"category": "Group", "row_count": "Rows", "measured_count": "Non-null measures", "mean": label}),
                                 hide_index=True, use_container_width=True)
                st.caption(f"Source: `{mart.database}.{mart.view}` · Mean over non-null {mart.charts[chart][1]} values. Unweighted descriptive aggregate; no significance or causal claim.")
        except DataUnavailable as exc:
            st.info("Results not available yet. " + str(exc))
    with definitions_col:
        note(mart)
    if mart.key == "youth":
        st.subheader("School-day duration and perceived impact")
        st.caption(f"Q3b duration bands × original Q7 response categories for {country or 'all countries'}. Counts and within-band percentages are unweighted descriptions; they do not establish causation.")
        try:
            with st.spinner("Loading Q3b–Q7 distribution…"):
                distribution = youth_duration_q7_distribution(country)
            if distribution:
                st.dataframe(distribution, hide_index=True, use_container_width=True)
            else:
                st.info("No Q3b–Q7 aggregate rows are available.")
        except DataUnavailable as exc:
            st.info("Q3b–Q7 distribution is unavailable. " + str(exc))


def eda_page():
    heading("EDA Report", "Current V1 modeling report and descriptive Gold source analyses.")
    render_final_eda()
    st.divider()
    final_report = Path(__file__).parents[1] / "docs" / "FINAL_ANALYSIS.md"
    if final_report.is_file():
        st.markdown(final_report.read_text(encoding="utf-8"))
    st.divider()
    st.subheader("Historical SQL Gold EDA")
    output = Path(__file__).parents[1] / "backend" / "src" / "eda" / "output"
    report_file = output / "eda_report.md"
    if not report_file.exists():
        st.info("The live EDA report has not been generated. Connect SQL Server, run backend/src/eda/run_eda.py, then refresh this page.")
        return
    text = report_file.read_text(encoding="utf-8")
    block = []
    for line in text.splitlines():
        if line.startswith("![") and "](" in line and line.endswith(")"):
            if block:
                st.markdown("\n".join(block))
                block = []
            label, filename = line[2:].split("](", 1)
            figure = output / filename[:-1]
            if figure.is_file() and figure.resolve().parent == output.resolve():
                st.image(str(figure), caption=label, use_container_width=True)
        else:
            block.append(line)
    if block:
        st.markdown("\n".join(block))
    st.download_button("Download EDA report (.md)", text, file_name="eda_report.md", mime="text/markdown")


def ask(mart):
    heading("Ask the Analysis", "Ask about the selected mart and create a source-aware research note.")
    st.info("Questions use mart definitions, available Gold summaries, and the current V1 ML evaluation when available.")

    st.subheader("Suggested questions")
    cols = st.columns(3)
    for i, suggestion in enumerate(mart.questions):
        if cols[i].button(suggestion, key=f"suggest_{mart.key}_{i}", use_container_width=True):
            st.session_state[f"question_{mart.key}"] = suggestion
    question = st.text_area("Your question", key=f"question_{mart.key}", placeholder="Ask about definitions, coverage, or what the evidence can support…", height=96)
    scope = (question,)
    report_key = f"report_{mart.key}"
    if st.button("Generate Report", type="primary", use_container_width=True):
        st.session_state.pop(report_key, None)
        if not question.strip():
            st.warning("Enter a question before generating a report.")
        else:
            with st.spinner("Asking the local model and preparing the report…"):
                try:
                    gold_summaries = []
                    for chart_label in mart.charts:
                        try:
                            rows, measure_label = aggregates(mart.key, chart_label)
                            gold_summaries.append({"chart": chart_label, "measure": measure_label,
                                                   "source_view": f"{mart.database}.{mart.view}",
                                                   "weighting": "unweighted descriptive", "rows": rows})
                        except DataUnavailable as exc:
                            st.warning("Live Gold summaries are unavailable: " + str(exc))
                            gold_summaries = []
                            break
                    if mart.key == "youth":
                        try:
                            gold_summaries.append({"chart": "Q3b duration × Q7 response distribution",
                                                   "source_view": f"{mart.database}.{mart.view}",
                                                   "country_scope": "all countries", "weighting": "unweighted descriptive",
                                                   "rows": youth_duration_q7_distribution()})
                        except DataUnavailable as exc:
                            st.warning("Q3b–Q7 distribution is unavailable: " + str(exc))
                    response = generate_answer(evidence(mart, question, gold_summaries=gold_summaries,
                                                        ml_summary=safe_summary() if mart.key == "youth" else None))
                except LocalModelUnavailable as exc:
                    st.error(str(exc))
                else:
                    report = (f"# {mart.title} — analysis note\n\n**Question:** {question}\n\n"
                              f"**Source:** `{mart.database}.{mart.view}`\n\n"
                              f"**Population:** {mart.population}\n\n**Grain:** {mart.grain}\n\n"
                              f"## Answer\n\n{response}\n\n## Measures\n\n" + "\n".join(f"- {v}" for v in mart.measures)
                              + "\n\n## Limitations\n\n" + "\n".join(f"- {v}" for v in mart.limitations)
                              + "\n\nThis note uses reviewed definitions and available unweighted Gold group summaries. It does not inspect individual responses or establish statistical significance.\n")
                    st.session_state[report_key] = {"scope": scope, "text": report}
    saved = st.session_state.get(report_key)
    if saved and saved["scope"] == scope:
        st.subheader("Report preview")
        st.markdown(saved["text"])
        st.download_button("Download report (.md)", saved["text"], file_name=f"{mart.key}-analysis-note.md", mime="text/markdown")
    else:
        st.info("No report yet. Choose a question and select Generate Report.")


mart = MARTS[st.session_state.mart]
banner(mart)
mart = MARTS[st.session_state.mart]
if st.session_state.page == "Mart Overview":
    overview(mart)
elif st.session_state.page == "EDA Report":
    eda_page()
elif st.session_state.page == "Youth Clusters":
    render_clusters()
elif st.session_state.page == "Machine Learning":
    render_models()
else:
    ask(mart)
