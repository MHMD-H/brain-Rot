"""Brain Rot Insights — research-facing Streamlit explorer."""

from pathlib import Path

import streamlit as st

from catalog import MARTS
from data_service import DataUnavailable, aggregates, countries, model_runs


st.set_page_config(page_title="Brain Rot Insights", layout="wide", initial_sidebar_state="collapsed")
st.markdown(f"<style>{(Path(__file__).parent / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

if "mart" not in st.session_state:
    st.session_state.mart = "youth"
if "page" not in st.session_state:
    st.session_state.page = "Mart Overview"


def banner(mart):
    brand_col, mart_col = st.columns([2, 1], vertical_alignment="bottom")
    with brand_col:
        st.markdown('<div class="brand">Brain Rot <span>Insights</span></div><div class="brand-subtitle">Research evidence across five independent data marts</div>', unsafe_allow_html=True)
    with mart_col:
        st.selectbox("Selected data mart", list(MARTS), format_func=lambda key: MARTS[key].title, key="mart")
    st.radio("Explore", ["Mart Overview", "Cluster Explorer", "Ask the Analysis"], horizontal=True,
             key="page", label_visibility="collapsed")
    selected = MARTS[st.session_state.mart]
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


def cluster(mart):
    heading("Cluster Explorer", "Inspect evaluated runs for one source and one mart at a time.")
    try:
        runs = model_runs(mart.key)
    except DataUnavailable as exc:
        st.error(str(exc))
        return
    if not runs:
        st.info("Results not available yet. Add a validated aggregate model run for this mart to inspect its clusters. No model is trained by this app.")
        st.caption(f"Selected mart: `{mart.database}.{mart.view}`")
        return
    run = st.selectbox("Model run", runs, format_func=lambda item: item["run_id"], key=f"run_{mart.key}")
    st.markdown(f"**Features:** {', '.join(run['features'])}  \n**Preprocessing:** {run['preprocessing']}")
    st.caption(f"Model run: {run['run_id']} · Source: {mart.database}.{run['source_view']} · Validation: {run['validation_reference']}")
    st.subheader("Evaluation metrics")
    st.json(run["metrics"], expanded=True)
    import pandas as pd
    frame = pd.DataFrame([{"Cluster": str(c["id"]), "Size": int(c["size"])} for c in run["clusters"]])
    st.bar_chart(frame.set_index("Cluster"), y="Size", color="#087F8C", use_container_width=True)
    choice = st.selectbox("Inspect cluster", run["clusters"], format_func=lambda c: str(c["id"]), key=f"cluster_{mart.key}")
    st.markdown(f"**Aggregate profile: cluster {choice['id']}**")
    st.json(choice["profile"], expanded=True)
    st.caption("Profiles are aggregate model output. Cluster labels describe this run only; they are not diagnoses or causal effects.")


def answer(mart, question, run):
    q = question.lower()
    if not q.strip():
        return "Enter a question or choose a suggestion."
    if any(term in q for term in ("cause", "caus", "prove", "سبب", "يؤدي")):
        return "The available observational or descriptive aggregates cannot establish causation. A controlled design and appropriate validation would be needed."
    if mart.key == "ukhls" and any(term in q for term in ("trend", "time", "longitudinal", "social-media", "social media", "سوشيال")):
        return "Only Wave 15 is loaded, so a longitudinal trend cannot be estimated. Social-media hours are absent from this file; internet-use frequency is a different measure."
    if mart.key == "parent" and any(term in q for term in ("action", "concern", "الإجراء", "قلق")):
        return "Specific Q8 concern and Q10 action item meanings have not been verified, so this evidence cannot answer that question yet."
    if mart.key == "interruption" and any(term in q for term in ("age", "العمر")):
        return "The experiment does not document participant ages. An age-specific conclusion is unavailable."
    if "cluster" in q or "كلاستر" in q:
        if not run:
            return "Validated clustering output is not available for this mart. No cluster claim can be made yet."
        return (f"Run {run['run_id']} uses {', '.join(run['features'])}. "
                f"Recorded evaluation metrics: {run['metrics']}. "
                "The aggregate cluster profiles appear in the report and Cluster Explorer. "
                "A substantive interpretation still requires the recorded validation reference and feature definitions.")
    return (f"The documented question for {mart.title} is: {mart.question} "
            f"Its measures are {' '.join(mart.measures)} "
            "Definitions alone do not establish a numerical association. Inspect validated Gold aggregates in Mart Overview; a tested association analysis is required for a relationship or performance claim.")


def ask(mart):
    heading("Ask the Analysis", "Ask about the selected mart and create a source-aware research note.")
    st.info("This page currently writes a definition-grounded report. A local LLM is not connected yet; numerical and cluster claims require validated results.")
    st.subheader("Suggested questions")
    cols = st.columns(3)
    for i, question in enumerate(mart.questions):
        if cols[i].button(question, key=f"suggest_{mart.key}_{i}", use_container_width=True):
            st.session_state[f"question_{mart.key}"] = question
    question = st.text_area("Your question", key=f"question_{mart.key}", placeholder="Ask about definitions, coverage, or what the evidence can support…", height=96)
    try:
        runs = model_runs(mart.key)
    except DataUnavailable as exc:
        st.error(str(exc))
        runs = []
    run = runs[0] if runs else None
    if st.button("Generate Report", type="primary", use_container_width=True):
        if not question.strip():
            st.warning("Enter a question before generating a report.")
        else:
            with st.spinner("Preparing a source-aware report…"):
                response = answer(mart, question, run)
                model_section = ""
                if run:
                    model_section = ("\n\n## Validated aggregate model output\n\n"
                                     f"Validation reference: {run['validation_reference']}\n\n"
                                     f"Features: {', '.join(run['features'])}\n\n"
                                     f"Preprocessing: {run['preprocessing']}\n\n"
                                     + "Metrics: " + ", ".join(f"{k}: {v}" for k, v in run["metrics"].items())
                                     + "\n\n" + "\n".join(f"- Cluster {c['id']}: size {c['size']}; aggregate profile {c['profile']}" for c in run["clusters"]))
                report = (f"# {mart.title} — analysis note\n\n**Question:** {question}\n\n"
                          f"**Source:** {mart.database}.{mart.view}\n\n"
                          f"**Model run:** {run['run_id'] if run else 'None validated for this mart'}\n\n"
                          f"## Answer\n\n{response}\n\n## Measures\n\n" + "\n".join(f"- {v}" for v in mart.measures)
                          + model_section + "\n\n## Limitations\n\n" + "\n".join(f"- {v}" for v in mart.limitations)
                          + "\n\nThis note uses reviewed definitions and optional aggregate model metadata. It does not inspect individual responses or establish statistical significance.\n")
                st.session_state[f"report_{mart.key}"] = report
    report = st.session_state.get(f"report_{mart.key}")
    if report:
        st.subheader("Report preview")
        st.markdown(report)
        st.download_button("Download report (.md)", report, file_name=f"{mart.key}-analysis-note.md", mime="text/markdown")
    else:
        st.info("No report yet. Choose a question and select Generate Report.")


mart = MARTS[st.session_state.mart]
banner(mart)
mart = MARTS[st.session_state.mart]
if st.session_state.page == "Mart Overview":
    overview(mart)
elif st.session_state.page == "Cluster Explorer":
    cluster(mart)
else:
    ask(mart)
