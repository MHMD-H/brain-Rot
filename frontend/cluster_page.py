"""Aggregate-only presentation of the local FL579 youth clustering run."""

import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st


SUMMARY = Path(__file__).parents[1] / "backend" / "src" / "model" / "youth_clustering" / "output" / "cluster_summary.json"
COLORS = ["#087F8C", "#DB7649", "#6E64A3", "#A57726", "#5B8D54",
          "#C05B80", "#3374A4", "#845C48", "#6F8791", "#A23D4C"]
Q7_VALID = ["1", "2", "3", "4", "5"]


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
        "Respondents": c["size"],
        "Share (%)": c["share_percent"],
        "Mean school-day hours": c["mean_hours"],
        "Mean age": c["mean_age"],
        "Profile": c["title"],
    } for c in clusters])


def render():
    st.title("Youth Clusters")
    st.markdown(
        '<p class="lede">Explore age, gender, and reported school-day social-media patterns in FL579 youth responses, ages 16–18. '
        'Each person appears once; the five-source mart’s repeated matches are excluded from training.</p>',
        unsafe_allow_html=True,
    )
    try:
        run = load_summary()
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        st.error(str(exc))
        return
    if run is None:
        st.info(
            "No clustering run is available yet. From the repository root, run "
            "`python backend/src/model/youth_clustering/train.py`, then refresh this page."
        )
        return

    st.caption(
        f"Source: `{run['source_gold_view']}` exported as `{run['source_file']}` · "
        f"Run: {run['generated_utc'][:10]} · Unweighted descriptive analysis"
    )
    a, b, c, d = st.columns(4)
    a.metric("Distinct youth", f"{run['distinct_youth']:,}",
             help="One FL579 youth response per person; repeated final-mart rows removed.")
    b.metric("Selected clusters", run["selected_k"],
             help="Chosen using training data only from the documented K grid.")
    c.metric("Train Silhouette", f"{run['train_metrics']['silhouette']:.3f}",
             help="Higher means more separated clusters in the training feature space.")
    d.metric("Held-out Silhouette", f"{run['test_metrics']['silhouette']:.3f}",
             help="Measured once after K was selected; test respondents were not used to fit preprocessing.")

    st.markdown(
        '<div class="cluster-notice">These are usage profiles, not diagnoses. '
        'Q7 is shown for context and was never used to form the clusters. '
        'This run may separate discrete age and gender categories more than usage duration; inspect each profile. '
        'The CSV has not yet been reconciled with the live SQL view.</div>',
        unsafe_allow_html=True,
    )
    frame = cluster_table(run["clusters"])
    palette = COLORS[:len(frame)]
    top_left, top_right = st.columns([1.1, 1], gap="large")
    with top_left:
        st.subheader("How many youths are in each cluster?")
        bars = alt.Chart(frame).mark_bar(cornerRadiusEnd=5).encode(
            x=alt.X("Respondents:Q", title="Distinct youth responses"),
            y=alt.Y("Cluster:N", sort=frame["Cluster"].tolist(), title=None),
            color=alt.Color("Cluster:N", scale=alt.Scale(domain=frame["Cluster"].tolist(), range=palette),
                            legend=None),
            tooltip=["Cluster:N", "Respondents:Q", "Share (%):Q", "Profile:N"],
        ).properties(height=max(260, len(frame) * 42))
        st.altair_chart(bars, use_container_width=True)
    with top_right:
        st.subheader("Typical age and school-day use")
        dots = alt.Chart(frame).mark_circle(opacity=.85, stroke="#102A43", strokeWidth=.7).encode(
            x=alt.X("Mean school-day hours:Q", title="Mean reported social-media hours on a school day",
                    scale=alt.Scale(zero=False)),
            y=alt.Y("Mean age:Q", title="Mean age (years)", scale=alt.Scale(domain=[15.8, 18.2])),
            size=alt.Size("Respondents:Q", title="Youth responses", scale=alt.Scale(range=[180, 1400])),
            color=alt.Color("Cluster:N", scale=alt.Scale(domain=frame["Cluster"].tolist(), range=palette),
                            legend=alt.Legend(title="Cluster")),
            tooltip=["Cluster:N", "Respondents:Q", "Mean school-day hours:Q", "Mean age:Q", "Profile:N"],
        ).properties(height=max(260, len(frame) * 42))
        st.altair_chart(dots, use_container_width=True)
    st.caption("Each point represents one cluster average; point size reflects its number of youths. The plot does not show individual responses.")
    st.dataframe(frame, hide_index=True, use_container_width=True)

    chosen = st.selectbox("Explore one cluster", [c["id"] for c in run["clusters"]],
                          format_func=lambda x: f"Cluster {x + 1} — {next(c['title'] for c in run['clusters'] if c['id'] == x)}")
    cluster = next(c for c in run["clusters"] if c["id"] == chosen)
    st.subheader(f"Cluster {chosen + 1}: {cluster['title']}")
    st.write(cluster["description"])
    st.caption(
        f"{cluster['size']:,} youths ({cluster['share_percent']:.1f}% of the cohort) · "
        f"Median {cluster['median_hours']:.2f} school-day hours · Mean age {cluster['mean_age']:.2f} years"
    )
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("**Age composition**")
        age = pd.DataFrame({"Age": list(cluster["age_counts"]), "Youth": list(cluster["age_counts"].values())})
        st.bar_chart(age.set_index("Age"), color="#087F8C", x_label="Age (years)", y_label="Youth responses")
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
        st.caption(f"Q7 don't know, missing, or other/inapplicable: {excluded:,} youths. These responses are not silently converted to the 1–5 scale.")

    with st.expander("How was K chosen and tested?"):
        st.write(
            f"The training set has {run['train_rows']:,} youths and the held-out test set has "
            f"{run['test_rows']:,}. For each K, K-Means++ ran {run['method']['n_init']} "
            "initializations on training data. The chosen K has the highest training "
            "Silhouette among configurations with no cluster under 1% of training; "
            "Davies–Bouldin breaks ties. The frozen model then assigned test respondents once."
        )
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
            "test respondents. "
            "Higher Silhouette and lower Davies–Bouldin indicate clearer separation; "
            "neither is an accuracy percentage, has a universal pass threshold, or proves clinical meaning."
        )

    with st.expander("What do the columns and terms mean?"):
        st.markdown(
            "- **Cluster:** a numbered group formed from similarity in age, reported school-day hours, and gender response. The number is an identifier, not a rank.\n"
            "- **Respondents / Share:** distinct FL579 youth and their percentage of this cohort.\n"
            "- **Mean / median school-day hours:** reported social-media duration on a school day; the median is the middle response.\n"
            "- **Age:** youth age in years, limited to 16–18.\n"
            "- **Gender response:** the recorded category, encoded with OneHotEncoder during training; it is not a measure of wellbeing.\n"
            "- **Country:** available in the source for context but excluded from this model to avoid country indicators dominating the distance.\n"
            "- **Q7:** the youth's *perceived* impact of social media on mental wellbeing: 1 very positive through 5 very negative. Don't know, missing, and inapplicable stay separate. Q7 is excluded from training.\n"
            "- **K:** number of clusters. **K-Means++:** method for choosing starting centers. **n_init:** repeated starting attempts for each K.\n"
            "- **Silhouette:** separation score from −1 to 1; higher is better. **Davies–Bouldin:** cluster overlap score; lower is better. Both are internal clustering measures.\n"
            "- **Train / test:** different youth respondents. The test set was kept out of parameter selection and preprocessing fitting.\n"
            "- **CRT / interruption task:** group matches from independent cognitive studies in the final mart. They are excluded from this youth model; they do not refer to the same individuals."
        )
