"""Aggregate-only presentation of the local FL579 youth clustering run."""

import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st


SUMMARY = Path(__file__).parents[1] / "backend" / "src" / "model" / "youth_clustering" / "output" / "cluster_summary.json"
FACTOR_SUMMARY = SUMMARY.parent / "factor_multifeature" / "cluster_summary.json"
SIMPLE_SUMMARY = SUMMARY.parent / "simple_all_youth" / "report.json"
UNIQUE_SUMMARY = SUMMARY.parent / "unique_youth" / "cluster_summary.json"
BASELINE_SUMMARY = SUMMARY.parent / "all_column_baseline" / "baseline_summary.json"
COLORS = ["#087F8C", "#DB7649", "#6E64A3", "#A57726", "#5B8D54",
          "#C05B80", "#3374A4", "#845C48", "#6F8791", "#A23D4C"]
Q7_VALID = ["1", "2", "3", "4", "5"]
FEATURE_MEANINGS = {
    "age_years": "FL579 youth age in years (16–18).",
    "country": "FL579 youth country code.",
    "gender_group": "Harmonized FL579 youth gender response.",
    "youth_social_media_hours": "FL579 youth reported social-media hours on a school day.",
    "social_hours_band_start": "Whole-hour start of the youth duration band used for group matching.",
    "parent_response_count": "Number of independent FL579 parent responses in the matched age, country, gender and use group.",
    "parent_avg_total_screen_hours": "Parent-group average estimated child total screen hours; not social-media hours.",
    "parent_avg_perceived_impact_ordinal": "Parent-group average perceived social-media impact on their child; parent question, not youth Q7.",
    "ukhls_response_count": "UKHLS respondent rows in the matched age and gender group.",
    "ukhls_avg_loneliness_score": "UKHLS group's mean loneliness frequency: 1 hardly ever/never, 2 sometimes, 3 often.",
    "ukhls_avg_ghq_caseness_score": "UKHLS group's mean GHQ caseness score, a separate distress measure.",
    "crt_performance_group": "Mendeley CRT score tier (low, medium, high) matched by age and whole-hour use band.",
    "mendeley_response_count": "Mendeley survey responses in the matched age, hour band and CRT tier.",
    "mendeley_avg_crt_score": "Matched Mendeley group's average Cognitive Reflection Test score.",
    "mendeley_avg_rspan_score": "Matched Mendeley group's average Reading Span working-memory score.",
    "interruption_task_code": "Independent experiment task: LD = Lexical Decision; PM = Prospective Memory.",
    "interruption_paired_task_count": "Paired participant-task rows in the matched experiment performance tier and task.",
    "interruption_participant_count": "Distinct experiment participants in the matched tier and task.",
    "interruption_avg_post_rt_seconds": "Matched experiment group's average post-interruption response time in seconds.",
    "interruption_avg_accuracy_delta": "Matched experiment group's average post-minus-pre accuracy change.",
    "rt_first_tertile_seconds": "First response-time tertile boundary, in seconds, used for experiment performance groups.",
    "rt_second_tertile_seconds": "Second response-time tertile boundary, in seconds, used for experiment performance groups.",
    "parent_matched": "1 when a parent group matched this mart row; 0 otherwise.",
    "ukhls_matched": "1 when a UKHLS group matched; 0 otherwise.",
    "mendeley_matched": "1 when a Mendeley group matched; 0 otherwise.",
    "interruption_matched": "1 when an experiment group matched; 0 otherwise.",
}


def load_summary(path=SUMMARY):
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    required = {"selected_k", "clusters", "train_metrics", "test_metrics", "grid"}
    if not required <= data.keys() or len(data["clusters"]) != data["selected_k"]:
        raise ValueError("The clustering summary is incomplete. Rerun the training command.")
    return data


def cluster_table(clusters):
    return pd.DataFrame([{
        "Cluster": f"Cluster {c['id'] + 1}",
        "Mart rows": c["size"],
        "Distinct youths": c["distinct_youth"],
        "Share of mart rows (%)": c["share_percent"],
        "Mean school-day hours": c["mean_hours"],
        "Mean CRT score": c["feature_details"]["mendeley_avg_crt_score"]["mean"],
        "Mean age": c["mean_age"],
        "Profile": c["title"],
    } for c in clusters])


def render_baseline():
    run = load_summary(BASELINE_SUMMARY)
    if run is None:
        st.info("Run `python backend/src/model/youth_clustering/comparisons/train_all_columns_baseline.py` to generate the original comparison.")
        return
    st.caption(f"Original all-column baseline · {run['source_file']} · {run['generated_utc'][:10]}")
    a, b, c, d = st.columns(4)
    a.metric("Final-mart rows", f"{run['source_rows']:,}")
    b.metric("Distinct youths", f"{run['distinct_youth']:,}")
    c.metric("Clusters", run["selected_k"])
    d.metric("Held-out Silhouette", f"{run['test_metrics']['silhouette']:.3f}")
    st.info("This retained baseline uses all final-mart rows and all non-ID, non-Q7 columns. Its clusters mainly separate rows with and without cognitive-source matches. Its score cannot be compared directly with the focused matched-only run because the populations and features differ.")
    frame = pd.DataFrame([{
        "Cluster": f"Cluster {item['id'] + 1}",
        "Meaning": item["title"],
        "Mart rows": item["size"],
        "Distinct youths": item["distinct_youth"],
        "Matched rows": item["matched_rows"],
        "Mean school-day hours": item["mean_hours"],
        "Mean age": item["mean_age"],
    } for item in run["clusters"]])
    bars = alt.Chart(frame).mark_bar(cornerRadiusEnd=5).encode(
        x=alt.X("Mart rows:Q"), y=alt.Y("Cluster:N", sort=frame["Cluster"].tolist()),
        color=alt.Color("Cluster:N", scale=alt.Scale(domain=frame["Cluster"].tolist(), range=COLORS[:len(frame)]), legend=None),
        tooltip=["Cluster:N", "Meaning:N", "Mart rows:Q", "Distinct youths:Q", "Matched rows:Q"],
    ).properties(height=230)
    st.altair_chart(bars, use_container_width=True)
    st.dataframe(frame, hide_index=True, use_container_width=True)
    with st.expander("Original features and validation"):
        st.write("**Training columns:** " + ", ".join(f"`{name}`" for name in run["feature_columns"]))
        st.write(f"Train Silhouette: {run['train_metrics']['silhouette']:.3f}; held-out Silhouette: {run['test_metrics']['silhouette']:.3f}.")
        st.write("Q7 and IDs were excluded. Respondents stayed in one train/test split.")


def render_simple():
    if not SIMPLE_SUMMARY.is_file():
        st.info("Run `python backend/src/model/youth_clustering/train_simple.py` to generate this view.")
        return
    run = json.loads(SIMPLE_SUMMARY.read_text(encoding="utf-8"))
    st.markdown('<p class="lede">One record per youth, including linked and unlinked participants.</p>', unsafe_allow_html=True)
    a, b, c, d = st.columns(4)
    a.metric("Distinct youths", f"{run['distinct_youth']:,}")
    b.metric("Linked / unlinked", f"{run['linked_youth']:,} / {run['unlinked_youth']:,}")
    c.metric("Clusters", run["selected_k"])
    d.metric("Held-out Silhouette", f"{run['test_silhouette']:.3f}")
    st.info("The linked status is shown after clustering and is not a training feature. Missing Mendeley values for unlinked youths were filled using training medians. These are exploratory groups, not verified cognitive profiles or diagnoses.")
    frame = pd.DataFrame([{
        "Cluster": f"Cluster {item['id'] + 1}",
        "Youths": item["youths"], "Linked": item["linked"],
        "Unlinked": item["unlinked"], "Mean school-day hours": item["mean_hours"],
        "Mean age": item["mean_age"], "Most common country": item["top_country"],
        "Most common gender": item["top_gender"],
    } for item in run["clusters"]])
    coverage = frame.melt(id_vars="Cluster", value_vars=["Linked", "Unlinked"],
                          var_name="Match status", value_name="Count")
    chart = alt.Chart(coverage).mark_bar().encode(
        x=alt.X("Cluster:N", title=None), y=alt.Y("Count:Q", title="Youths"),
        color=alt.Color("Match status:N", scale=alt.Scale(
            domain=["Linked", "Unlinked"], range=["#087F8C", "#DB7649"])),
        tooltip=["Cluster:N", "Match status:N", "Count:Q"],
    ).properties(height=340)
    st.altair_chart(chart, use_container_width=True)
    st.dataframe(frame, hide_index=True, use_container_width=True)
    chosen = st.selectbox("Inspect a cluster", [item["id"] for item in run["clusters"]],
                          format_func=lambda number: f"Cluster {number + 1}")
    cluster = next(item for item in run["clusters"] if item["id"] == chosen)
    q7_labels = {"1": "Very positive", "2": "Rather positive", "3": "Neutral",
                 "4": "Rather negative", "5": "Very negative", "6": "Don't know",
                 "missing": "Missing", "other": "Other / inapplicable"}
    q7 = pd.DataFrame([{"Q7 response": q7_labels.get(code, code), "Youths": count}
                       for code, count in cluster["q7_counts"].items()])
    st.subheader("Youth perceived impact (Q7), shown after training")
    st.bar_chart(q7.set_index("Q7 response"), color="#3374A4")
    with st.expander("Simple pipeline and evaluation"):
        st.write("1. Mark linked and unlinked rows. 2. Keep one row per youth and average varying Mendeley group measures. 3. Train on the seven selected features. 4. Choose K using training Silhouette; measure held-out Silhouette and Davies–Bouldin once.")
        st.write("**Features:** " + ", ".join(f"`{name}`" for name in run["features"]))
        st.write(f"Train: {run['train_youth']:,} youths; test: {run['test_youth']:,} youths. Train Silhouette: {run['train_silhouette']:.3f}; held-out Silhouette: {run['test_silhouette']:.3f}; held-out Davies–Bouldin: {run['test_davies_bouldin']:.3f}.")
        st.dataframe(pd.DataFrame(run["k_grid"]), hide_index=True, use_container_width=True)
        st.write("**Missing before preprocessing:**", run["missing_before"])


def render_factor():
    try:
        run = load_summary(FACTOR_SUMMARY)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        st.error(str(exc))
        return
    if run is None:
        st.info("Run `python backend/src/model/youth_clustering/train_factor.py` to generate this view.")
        return

    st.markdown(
        '<p class="lede">Balanced multi-feature K-Means clustering across ages 16–18 using log-winsorized '
        'school-day hours, train-only country usage context, gender, and parent/UKHLS context.</p>',
        unsafe_allow_html=True,
    )
    st.caption(
        f"Mode: `{run.get('feature_mode', 'pca_multifeature')}` · "
        f"Source: `{run['source_file']}` · "
        f"Run: {run['generated_utc'][:10]} · Unweighted descriptive analysis"
    )
    a, b, c, d, e = st.columns(5)
    a.metric("Distinct youths", f"{run['distinct_youth']:,}")
    b.metric("Selected clusters", run["selected_k"])
    c.metric("Train Silhouette", f"{run['train_metrics']['silhouette']:.3f}")
    d.metric("Held-out Silhouette", f"{run['test_metrics']['silhouette']:.3f}")
    e.metric("Davies–Bouldin", f"{run['test_metrics']['davies_bouldin']:.3f}")

    baseline = run.get("naive_multifeature_baseline")
    if baseline:
        st.success(
            f"Multi-feature fix vs naive baseline (same split, K={baseline['k']}): "
            f"Naive MinMax + OneHot(country) [{baseline['raw_feature_dims']} dims] -> "
            f"Train Silhouette **{baseline['train_silhouette']:.3f}**, Test **{baseline['test_silhouette']:.3f}** | "
            f"Fixed `{run.get('feature_mode')}` [{run.get('latent_dimensions')} dims] -> "
            f"Train Silhouette **{run['train_metrics']['silhouette']:.3f}**, Test **{run['test_metrics']['silhouette']:.3f}**."
        )

    frame = pd.DataFrame([{
        "Cluster": f"Cluster {item['id'] + 1}",
        "Respondents": item["size"],
        "Share (%)": item["share_percent"],
        "Median hours": item.get("median_hours", item["mean_hours"]),
        "Mean hours": item["mean_hours"],
        "Mean age": item["mean_age"],
        "Profile": item["title"],
    } for item in run["clusters"]])
    palette = COLORS[:len(frame)]
    bars = alt.Chart(frame).mark_bar(cornerRadiusEnd=5).encode(
        x=alt.X("Respondents:Q", title="Distinct youth responses"),
        y=alt.Y("Cluster:N", sort=frame["Cluster"].tolist(), title=None),
        color=alt.Color("Cluster:N", scale=alt.Scale(domain=frame["Cluster"].tolist(), range=palette), legend=None),
        tooltip=["Cluster:N", "Respondents:Q", "Share (%):Q", "Profile:N"],
    ).properties(height=max(260, len(frame) * 38))
    st.altair_chart(bars, use_container_width=True)
    st.dataframe(frame, hide_index=True, use_container_width=True)


def render():
    st.title("Youth Clusters")
    view = st.radio(
        "Choose clustering run",
        ["Multi-feature Factor (PCA)", "All distinct youths", "Linked youths only", "Matched scenarios", "Original two-cluster baseline"],
        horizontal=True,
    )
    if view == "Multi-feature Factor (PCA)":
        render_factor()
        return
    if view == "All distinct youths":
        render_simple()
        return
    if view == "Original two-cluster baseline":
        try:
            render_baseline()
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            st.error(str(exc))
        return
    unique = view == "Linked youths only"
    unit = "Youths" if unique else "Mart rows"
    share_unit = "Share of youths (%)" if unique else "Share of mart rows (%)"
    st.markdown(
        '<p class="lede">Explore patterns across youth use, parent views, UKHLS wellbeing, '
        'and Mendeley tasks. Choose one youth per row or the original matched scenarios.</p>',
        unsafe_allow_html=True,
    )
    try:
        run = load_summary(UNIQUE_SUMMARY if unique else SUMMARY)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        st.error(str(exc))
        return
    if run is None:
        st.info(
            "No clustering run is available yet. From the repository root, run "
            f"`python backend/src/model/youth_clustering/comparisons/train_matched.py {'--unique-youth' if unique else ''}`, then refresh this page."
        )
        return

    st.caption(
        f"Source: `{run['source_gold_view']}` exported as `{run['source_file']}` · "
        f"Run: {run['generated_utc'][:10]} · Unweighted descriptive analysis"
    )
    a, b, c, d = st.columns(4)
    a.metric("Distinct youth records" if unique else "Matched mart rows", f"{run['matched_rows']:,}",
             help="One row per youth after collapsing matched scenarios." if unique else "Rows with both Mendeley and interruption group matches.")
    b.metric("Distinct youths", f"{run['distinct_youth']:,}",
             help="Unique FL579 youth IDs in the matched subset.")
    c.metric("Selected clusters", run["selected_k"],
             help="Chosen using training data only from the documented K grid.")
    d.metric("Held-out Silhouette", f"{run['test_metrics']['silhouette']:.3f}",
             help="Measured once after K was selected; all rows from a respondent stayed in one split.")

    st.markdown(
        '<div class="cluster-notice">This run covers age 18 only in the current export. '
        'It treats group-matched source measures as one integrated analytical record, as assumed for the course. '
        'Q7 and IDs are excluded from training. These clusters are not diagnoses or causal evidence. '
        'The CSV has not yet been reconciled with the live SQL view.</div>',
        unsafe_allow_html=True,
    )
    with st.expander("Which rows and columns trained the model?"):
        st.write(
            f"The complete export has {run['source_rows']:,} rows. "
            f"It has {run['matched_source_rows']:,} rows with both cognitive-source matches "
            f"and {run['excluded_unmatched_rows']:,} rows without them. "
            + (f"The matched scenarios were averaged to {run['matched_rows']:,} distinct youth records before splitting. "
               "Each youth has one training row. " if unique else
               "All rows of the same youth stay together in train or test. "
               "Each training row receives 1 / that youth's row count. ")
        )
        st.write("**Training columns:** " + ", ".join(f"`{name}`" for name in run["feature_columns"]))
        st.write(f"**Selected feature set:** `{run['selected_variant']}`. {len(run['numeric_columns'])} numeric measures plus country and gender were selected before searching K on training data.")
        st.write("**Descriptive and coverage columns:** " + ", ".join(f"`{name}`" for name in run["descriptive_only_columns"]))
        st.write("**Excluded from training and profiles:** " + ", ".join(f"`{name}`" for name in run["excluded_columns"]))
        st.caption("Q7 is shown afterward as context. Source group values follow the project's assumed integration; the join does not verify a person-level identity across studies.")
    frame = cluster_table(run["clusters"])
    if unique:
        frame = frame.rename(columns={"Mart rows": unit, "Share of mart rows (%)": share_unit})
    palette = COLORS[:len(frame)]
    st.subheader("Youths in each pattern" if unique else "Matched rows in each pattern")
    bars = alt.Chart(frame).mark_bar(cornerRadiusEnd=5).encode(
        x=alt.X(f"{unit}:Q", title="Distinct youths" if unique else "Matched mart rows"),
        y=alt.Y("Cluster:N", sort=frame["Cluster"].tolist(), title=None),
        color=alt.Color("Cluster:N", scale=alt.Scale(domain=frame["Cluster"].tolist(), range=palette),
                        legend=None),
        tooltip=["Cluster:N", f"{unit}:Q", "Distinct youths:Q", f"{share_unit}:Q", "Profile:N"],
    ).properties(height=max(260, len(frame) * 42))
    st.altair_chart(bars, use_container_width=True)
    st.dataframe(frame, hide_index=True, use_container_width=True)

    chosen = st.selectbox("Explore one cluster", [c["id"] for c in run["clusters"]],
                          format_func=lambda x: f"Cluster {x + 1} — {next(c['title'] for c in run['clusters'] if c['id'] == x)}")
    cluster = next(c for c in run["clusters"] if c["id"] == chosen)
    st.subheader(f"Cluster {chosen + 1}: {cluster['title']}")
    st.write(cluster["description"])
    st.caption(
        f"{cluster['size']:,} {unit.lower()} from {cluster['distinct_youth']:,} youths "
        f"({cluster['share_percent']:.1f}% of {unit.lower()}) · "
        f"Median {cluster['median_hours']:.2f} school-day hours · Age 18 in this matched run"
    )
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("**Source-measure pattern**")
        st.caption("Color shows how far a cluster mean is from the matched-cohort mean for that measure; compare within a row, not across different units.")
        heat = pd.DataFrame([{
            "Cluster": f"Cluster {c['id'] + 1}",
            "Measure": FEATURE_MEANINGS[name],
            "Difference (SD)": ((c["feature_details"][name]["mean"] - run["cohort_measures"][name]["mean"]) /
                                run["cohort_measures"][name]["std"]
                                if c["feature_details"][name]["mean"] is not None and
                                run["cohort_measures"][name]["std"] > 0 else None),
            "Original mean": c["feature_details"][name]["mean"],
        } for c in run["clusters"] for name in run["numeric_columns"]]).dropna(subset=["Difference (SD)"])
        chart = alt.Chart(heat).mark_rect().encode(
            x=alt.X("Cluster:N", sort=[f"Cluster {c['id'] + 1}" for c in run["clusters"]]),
            y=alt.Y("Measure:N", title=None),
            color=alt.Color("Difference (SD):Q", scale=alt.Scale(scheme="redblue", domainMid=0),
                            title="Difference from cohort (SD)"),
            tooltip=["Cluster:N", "Measure:N", "Original mean:Q", "Difference (SD):Q"],
        ).properties(height=330)
        st.altair_chart(chart, use_container_width=True)
        st.markdown("**Reported school-day hours**")
        hours = pd.DataFrame({"Hours band": list(cluster["hours_band_counts"]),
                              "Youth": list(cluster["hours_band_counts"].values())})
        st.bar_chart(hours.set_index("Hours band"), color="#6E64A3", x_label="Hours band", y_label="Youth responses")
    with right:
        st.markdown("**Gender responses**")
        gender = pd.DataFrame({"Response": list(cluster["gender_counts"]),
                               "Youth": list(cluster["gender_counts"].values())})
        st.bar_chart(gender.set_index("Response"), color="#DB7649",
                     x_label="Recorded response", y_label="Youth responses")
        st.markdown("**Q7: perceived mental-wellbeing impact**")
        q7 = pd.DataFrame({
            "Q7 response": [run["q7_categories"][key] for key in Q7_VALID],
            "Youth": [cluster["q7_counts"][key] for key in Q7_VALID],
        })
        st.bar_chart(q7.set_index("Q7 response"), color="#3374A4",
                     x_label="Self-reported perception", y_label="Youth responses")
        excluded = sum(cluster["q7_counts"][key] for key in ("6", "missing", "other"))
        st.caption(f"Each youth is counted once within this cluster. Q7 don't know, missing, or other/inapplicable: {excluded:,} youths. " + ("Each youth belongs to exactly one cluster." if unique else "A youth can appear in another cluster through a different matched row."))

    st.subheader("All training features")
    st.caption(
        f"The table reports {unit.lower()} within the selected cluster. Missing means "
        "no source-group match or no measured value; the training pipeline imputes training "
        "medians, scales numbers, balances source blocks, and one-hot encodes country and gender."
    )
    feature_rows = []
    for name in run["feature_columns"]:
        detail = cluster["feature_details"][name]
        typical = (f"Top: {detail['top_value']} ({detail['top_count']:,} rows)"
                   if name in run["categorical_columns"] else
                   f"Mean: {detail['mean']}; median: {detail['median']}")
        feature_rows.append({
            "Feature": name, "Meaning": FEATURE_MEANINGS.get(name, "See the Gold catalog."),
            "Observed rows": detail["observed_rows"], "Missing rows": detail["missing_rows"],
            "Within-cluster summary": typical,
        })
    st.dataframe(pd.DataFrame(feature_rows), hide_index=True, use_container_width=True)
    st.caption("Group averages, including UKHLS loneliness, are matched source summaries under the project's integration assumption.")

    with st.expander("Coverage and descriptive columns"):
        coverage = []
        for name in run["descriptive_only_columns"]:
            detail = cluster["feature_details"][name]
            coverage.append({
                "Column": name, "Meaning": FEATURE_MEANINGS.get(name, "See the Gold catalog."),
                "Observed rows": detail["observed_rows"], "Missing rows": detail["missing_rows"],
                "Mean or top category": detail.get("mean", detail.get("top_value")),
            })
        st.dataframe(pd.DataFrame(coverage), hide_index=True, use_container_width=True)

    compare = st.selectbox(
        "Compare one numeric feature across clusters",
        run["numeric_columns"],
        format_func=lambda name: f"{name} — {FEATURE_MEANINGS.get(name, '')}",
    )
    comparison = pd.DataFrame([{
        "Cluster": f"Cluster {c['id'] + 1}",
        "Mean": c["feature_details"][compare]["mean"],
        "Observed rows": c["feature_details"][compare]["observed_rows"],
    } for c in run["clusters"]]).dropna(subset=["Mean"])
    if comparison.empty:
        st.info("This feature has no observed values in the selected run.")
    else:
        chart = alt.Chart(comparison).mark_bar(color="#087F8C", cornerRadiusEnd=4).encode(
            x=alt.X("Cluster:N", sort=[f"Cluster {c['id'] + 1}" for c in run["clusters"]]),
            y=alt.Y("Mean:Q", title=f"Mean {compare}"),
            tooltip=["Cluster:N", "Mean:Q", "Observed rows:Q"],
        ).properties(height=280)
        st.altair_chart(chart, use_container_width=True)
        st.caption(FEATURE_MEANINGS.get(compare, "See the Gold catalog."))

    category = st.selectbox(
        "Explore one categorical feature in this cluster",
        run["display_categorical_columns"],
        format_func=lambda name: f"{name} — {FEATURE_MEANINGS.get(name, '')}",
    )
    counts = cluster["feature_details"][category]["category_counts"]
    if counts:
        categories = pd.DataFrame({"Category": list(counts), unit: list(counts.values())})
        st.bar_chart(categories.set_index("Category"), color="#6E64A3",
                     x_label="Recorded category", y_label=unit)
    else:
        st.info("No observed categories in this cluster.")

    with st.expander("How was K chosen and tested?"):
        st.write(
            f"The training set has {run['train_rows']:,} {unit.lower()} from {run['train_respondents']:,} youths; "
            f"the held-out test set has {run['test_rows']:,} rows from {run['test_respondents']:,} youths. "
            f"For each K, K-Means++ ran {run['method']['n_init']} "
            "initializations on training data. Source blocks were scaled and balanced. "
            "The chosen K has the highest training "
            "Silhouette among configurations with no cluster representing under 1% of training youths; "
            "Davies–Bouldin breaks ties. The frozen model then assigned test respondents once."
        )
        st.write("**Training-only feature-set comparison**")
        st.dataframe(pd.DataFrame(run["variant_comparison"])[["variant", "k", "silhouette", "davies_bouldin", "smallest_distinct_youth"]], hide_index=True, use_container_width=True)
        grid = pd.DataFrame(run["grid"]).rename(columns={
            "k": "K", "silhouette": "Train Silhouette",
            "davies_bouldin": "Train Davies–Bouldin", "smallest_cluster": "Smallest train cluster",
            "inertia": "Train inertia",
        })
        st.dataframe(grid[["K", "Train Silhouette", "Train Davies–Bouldin",
                           "Smallest train cluster", "Train inertia"]],
                     hide_index=True, use_container_width=True)
        st.write(
            f"Held-out Silhouette: **{run['test_metrics']['silhouette']:.3f}** · "
            f"Held-out Davies–Bouldin: **{run['test_metrics']['davies_bouldin']:.3f}**. "
            f"Silhouette uses a fixed random sample of {run['method']['test_silhouette_sample']:,} "
            "test rows. "
            "Higher Silhouette and lower Davies–Bouldin indicate clearer separation; "
            "neither is an accuracy percentage, has a universal pass threshold, or proves clinical meaning."
        )

    with st.expander("What do the columns and terms mean?"):
        st.markdown(
            "- **Cluster:** a numbered group of similar analysis records. The number is an identifier, not a rank.\n"
            f"- **Records / Share:** {unit.lower()} in each cluster and their share of this modeled cohort.\n"
            "- **Distinct youths:** different FL579 youth respondents within that cluster. In the one-row view, each appears in exactly one cluster.\n"
            "- **Mean / median school-day hours:** reported social-media duration on a school day; the median is the middle response.\n"
            "- **Age:** youth age in years; all matched rows in this export are age 18, so age is descriptive here.\n"
            "- **Gender and country:** one-hot encoded training features with a reduced combined weight. CRT tier and task are descriptive only.\n"
            "- **Loneliness:** the UKHLS age × gender group mean on a 1–3 frequency scale. It belongs to other people and is used here only as a group-level matching feature.\n"
            "- **Q7:** the youth's *perceived* impact of social media on mental wellbeing: 1 very positive through 5 very negative. Don't know, missing, and inapplicable stay separate. Q7 is excluded from training.\n"
            "- **K:** number of clusters. **K-Means++:** method for choosing starting centers. **n_init:** repeated starting attempts for each K.\n"
            "- **Silhouette:** separation score from −1 to 1; higher is better. **Davies–Bouldin:** cluster overlap score; lower is better. Both are internal clustering measures.\n"
            "- **Train / test:** all rows of a youth respondent stay in one split. The test set was kept out of parameter selection and preprocessing fitting.\n"
            "- **CRT / interruption task:** group matches from cognitive studies; the course model treats them as integrated analytical context.\n"
            "- **Match flags and source counts:** used to describe coverage, not to determine distance or K."
        )
