"""Brain Rot Insights — research-facing Streamlit explorer."""

from pathlib import Path
from html import escape

import streamlit as st

from catalog import MARTS
from cluster_presentation import AXES, FEATURE_LABELS, GLOSSARY, describe, means
from data_service import DataUnavailable, aggregates, countries, model_runs, youth_duration_q7_distribution
from llm_service import LocalModelUnavailable, evidence, generate_answer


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


def cluster(mart):
    heading("Cluster Explorer", "Compare the recorded groups, their sizes, and what their measured profiles describe.")
    try:
        runs = model_runs(mart.key, include_exploratory=True)
    except DataUnavailable as exc:
        st.error(str(exc))
        return
    if not runs:
        st.info("No aggregate cluster report is available for this mart. No model is trained by this page.")
        st.caption(f"Selected mart: `{mart.database}.{mart.view}`")
        return
    run = st.selectbox("Model run", runs, format_func=lambda item: item["run_id"], key=f"run_{mart.key}")
    status = run["validation_status"]
    if status == "validated":
        st.success("Validated descriptive run: the held-out evaluation and source checks are recorded.")
    elif status == "rejected":
        st.error("Research-only groups: final validation rejected these clusters as unstable. The charts below show the training split for inspection, not a usable segmentation.")
    elif mart.key in ("youth", "parent"):
        st.warning("Exploratory run: the FL579 profiles were fitted on all model rows and have no untouched held-out test result.")
    else:
        st.warning("Exploratory small-sample run: the source validation permits descriptive cluster comparisons, with its recorded limitations.")
    if run.get("limitations") and mart.key in ("youth", "parent", "ukhls"):
        st.caption(run["limitations"])

    import pandas as pd
    import altair as alt

    clusters = run["clusters"]
    total = sum(int(item["size"]) for item in clusters)
    metrics = run["metrics"]
    score = metrics.get("test_silhouette") if status == "validated" else metrics.get("cv_silhouette", metrics.get("train_silhouette"))
    score_label = "Held-out silhouette" if status == "validated" else "CV silhouette" if "cv_silhouette" in metrics else "Training silhouette"
    summary_columns = st.columns(3)
    summary_columns[0].metric("People in displayed profiles", f"{total:,}")
    summary_columns[1].metric("Recorded clusters", str(len(clusters)))
    summary_columns[2].metric(score_label, f"{score:.3f}" if isinstance(score, (int, float)) else "Not available")
    st.caption(f"Profile scope: {'training split' if 'train_rows' in metrics else 'full fitted sample'} · Source: `{mart.database}.{run['source_view']}` · Run: {run['run_id']}")

    x_key, y_key, x_title, y_title = AXES[mart.key]
    colors = ["#2556bf", "#0b9a96", "#ef765e", "#8c68c4", "#d4a343", "#4d7890", "#d574a4"]
    points = pd.DataFrame([{"cluster": f"Cluster {item['id']}", "size": int(item["size"]),
                            "x": means(item)[x_key], "y": means(item)[y_key]}
                           for item in clusters])
    palette = alt.Scale(domain=points["cluster"].tolist(), range=colors[:len(points)])
    left, right = st.columns([1.65, 1], gap="large")
    with left:
        st.subheader("Cluster map")
        st.caption("Each bubble is one cluster's mean profile, sized by its training or fitted count. No individual responses are plotted.")
        base = alt.Chart(points).encode(
            x=alt.X("x:Q", title=x_title, scale=alt.Scale(zero=False)),
            y=alt.Y("y:Q", title=y_title, scale=alt.Scale(zero=False)),
            tooltip=["cluster:N", alt.Tooltip("x:Q", title=x_title, format=".3f"),
                     alt.Tooltip("y:Q", title=y_title, format=".3f"), "size:Q"],
        )
        bubbles = base.mark_circle(opacity=0.85, stroke="#ffffff", strokeWidth=2).encode(
            size=alt.Size("size:Q", scale=alt.Scale(range=[500, 2300]), legend=None),
            color=alt.Color("cluster:N", scale=palette, legend=None))
        labels = base.mark_text(dy=-26, fontSize=12, fontWeight="bold", color="#102a43").encode(text="cluster:N")
        st.altair_chart((bubbles + labels).properties(height=320), use_container_width=True)
    with right:
        st.subheader("Cluster size")
        donut = alt.Chart(points).mark_arc(innerRadius=58, outerRadius=104).encode(
            theta=alt.Theta("size:Q", stack=True), color=alt.Color("cluster:N", scale=palette),
            tooltip=["cluster:N", "size:Q"])
        st.altair_chart(donut.properties(height=320), use_container_width=True)

    st.subheader("What each cluster represents")
    cards = []
    for index, item in enumerate(clusters):
        title, sentence = describe(mart.key, item, clusters, status)
        share = 100 * int(item["size"]) / total
        cards.append(f'<article class="cluster-card" style="--cluster-color:{colors[index]}">'
                     f'<div class="cluster-card-top"><span>Cluster {escape(str(item["id"]))}</span>'
                     f'<strong>{int(item["size"]):,} people · {share:.1f}%</strong></div>'
                     f'<h3>{escape(title)}</h3><p>{escape(sentence)}</p></article>')
    st.markdown('<div class="cluster-grid">' + ''.join(cards) + '</div>', unsafe_allow_html=True)

    with st.expander("What the measures mean"):
        for term, definition in GLOSSARY[mart.key].items():
            st.markdown(f"**{term}:** {definition}")

    comparison = pd.DataFrame([{"Cluster": f"Cluster {item['id']}", "People": int(item["size"]),
                                **{FEATURE_LABELS.get(key, key): round(float(value), 3)
                                   for key, value in means(item).items()}}
                               for item in clusters])
    st.subheader("Compare recorded means")
    st.dataframe(comparison, hide_index=True, use_container_width=True)
    st.caption("These are descriptive means in the source units. Cluster names and colors are local to this run; they are not diagnoses or causal effects.")
    with st.expander("Model setup, metrics, and source report"):
        if run.get("limitations"):
            st.markdown(f"**Limits:** {run['limitations']}")
        st.markdown(f"**Features:** {', '.join(run['features'])}")
        st.markdown(f"**Preprocessing:** {run['preprocessing']}")
        st.markdown(f"**Source report:** `{run['validation_reference']}`")
        st.json(metrics, expanded=False)


def ask(mart):
    heading("Ask the Analysis", "Ask about the selected mart and create a source-aware research note.")
    try:
        runs = model_runs(mart.key)
    except DataUnavailable as exc:
        st.error(str(exc))
        runs = []
    run_key = f"run_{mart.key}"
    previous = st.session_state.get(run_key)
    run = next((item for item in runs if item["run_id"] == previous.get("run_id")), None) if isinstance(previous, dict) else None
    run = run or (runs[0] if runs else None)
    if run:
        st.caption(f"Validated model run: {run['run_id']} · {run['validation_reference']}")
        choices = ["All clusters", *(str(c["id"]) for c in run["clusters"])]
        cluster_choice = st.selectbox("Cluster", choices, key=f"ask_cluster_{mart.key}_{run['run_id']}")
        cluster_id = None if cluster_choice == "All clusters" else cluster_choice
    else:
        if mart.key in ("youth", "parent"):
            st.info("FL579 exploratory clusters are visible in Cluster Explorer, but this run has no held-out test result. Cluster-specific LLM questions stay unavailable; you can ask mart-level questions.")
        elif mart.key in ("memory", "interruption"):
            st.info("No fully validated cluster run is available for this Nature mart. Check Cluster Explorer for the current source decision; mart-level questions remain available.")
        else:
            st.info("No validated cluster run is available for this mart. You can ask mart-level questions; cluster-specific choices are unavailable.")
        cluster_id = None

    st.subheader("Suggested questions")
    cols = st.columns(3)
    for i, suggestion in enumerate(mart.questions):
        if cols[i].button(suggestion, key=f"suggest_{mart.key}_{i}", use_container_width=True):
            st.session_state[f"question_{mart.key}"] = suggestion
    question = st.text_area("Your question", key=f"question_{mart.key}", placeholder="Ask about definitions, coverage, or what the evidence can support…", height=96)
    scope = (question, run["run_id"] if run else None, cluster_id)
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
                    response = generate_answer(evidence(mart, question, run, cluster_id, gold_summaries))
                except LocalModelUnavailable as exc:
                    st.error(str(exc))
                else:
                    report = (f"# {mart.title} — analysis note\n\n**Question:** {question}\n\n"
                              f"**Source:** `{mart.database}.{mart.view}`\n\n"
                              f"**Cluster scope:** {cluster_id if cluster_id is not None else 'All clusters'}\n\n"
                              f"**Model run:** {run['run_id'] if run else 'None validated for this mart'}\n\n"
                              f"**Validation reference:** {run['validation_reference'] if run else 'No validated cluster run'}\n\n"
                              f"**Population:** {mart.population}\n\n**Grain:** {mart.grain}\n\n"
                              f"## Answer\n\n{response}\n\n## Measures\n\n" + "\n".join(f"- {v}" for v in mart.measures)
                              + "\n\n## Limitations\n\n" + "\n".join(f"- {v}" for v in mart.limitations)
                              + "\n\nThis note uses reviewed definitions, optional unweighted Gold group summaries, and optional aggregate model metadata. It does not inspect individual responses or establish statistical significance.\n")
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
elif st.session_state.page == "Cluster Explorer":
    cluster(mart)
else:
    ask(mart)
