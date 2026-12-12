"""Current V2 classification comparisons and hypothetical scenario inference."""
import joblib
import altair as alt
import pandas as pd
import streamlit as st

from catalog import MARTS
from current_run import (AUDIT, RUN_DIR, COHORTS, FEATURE_LABELS, MODEL_LABELS,
                         RunUnavailable, load_run, cv_choice, summary, training_defaults, model_path)
from llm_service import LocalModelUnavailable, evidence, generate_answer
from delivery_evidence import render_delivery_evidence

HOURS = {
    "youth_study_hours_school_day": "Study hours - school day",
    "youth_messaging_hours_school_day": "Messaging hours - school day",
    "youth_video_hours_school_day": "Video / TV / streaming hours - school day",
    "youth_gaming_hours_school_day": "Gaming hours - school day",
    "youth_total_screen_hours_school_day": "Total screen hours - school day",
    "youth_total_screen_hours_weekend": "Total screen hours - typical weekend day",
}
DELTA = "youth_screen_weekend_minus_schoolday_hours"


@st.cache_resource
def fitted_model(name, modified):
    return joblib.load(model_path(name))


@st.cache_data
def input_defaults(cohort, features, modified):
    return training_defaults(cohort, features)


def safe_summary():
    try:
        return summary(load_run())
    except RunUnavailable:
        return None


def render():
    st.title("Machine Learning - Final mart V2")
    st.caption("Three representations, three feature sets, three classifiers. Every test metric counts youths once.")
    try:
        audit = load_run()
    except RunUnavailable as exc:
        st.info(str(exc)); return
    previous_scenario = st.session_state.get("ml_scenario")
    if previous_scenario and previous_scenario.get("model") not in audit["results"]:
        st.session_state.pop("ml_scenario", None)
    cohort = st.selectbox("Data representation", list(COHORTS), format_func=COHORTS.get, key="ml_cohort")
    count = audit["cohorts"][cohort]
    candidates = {k: r for k, r in audit["results"].items() if r["cohort"] == cohort}
    recall_name = max(candidates, key=lambda k: candidates[k]["test"]["class_recall"]["positive"])
    recall_record = candidates[recall_name]
    chosen = cv_choice(audit, cohort)
    winner = audit["results"][chosen]
    a, b, c, d, e = st.columns(5)
    a.metric("Training youths", f"{count['train_youth']:,}")
    b.metric("Test youths", f"{count['test_youth']:,}")
    c.metric("Training rows", f"{count['train_rows']:,}")
    d.metric("Highest positive recall", f"{recall_record['test']['class_recall']['positive']:.2%}",
             help="Highest observed held-out positive recall among the nine comparisons in this representation; it is not the CV selection criterion.")
    e.metric("CV-selected ROC-AUC", f"{winner['test']['roc_auc_negative']:.3f}",
             help="Held-out ROC-AUC of the model selected by CV accuracy. Range 0-1; event = negative perceived impact. This is not a percent correctly classified.")
    st.caption(f"Positive-recall maximum: {MODEL_LABELS[recall_record['algorithm']]} / {FEATURE_LABELS[recall_record['feature_set']]}. This can differ from the CV-selected model.")
    st.caption("Positive: original Q7 1/2. Negative: 4/5. Neutral/missing excluded. Full and incomplete linkage are both included.")
    st.info(f"CV-selected: {MODEL_LABELS[winner['algorithm']]} / {FEATURE_LABELS[winner['feature_set']]} - "
            f"CV accuracy {winner['cv_accuracy']:.2%}; test accuracy {winner['test']['accuracy']:.2%}; ROC-AUC {winner['test']['roc_auc_negative']:.3f}. "
            "Selection uses training CV, not the highest test score.")
    rows = [{"Model": MODEL_LABELS[r["algorithm"]], "Features": FEATURE_LABELS[r["feature_set"]],
             "CV accuracy": r["cv_accuracy"], "Test accuracy": r["test"]["accuracy"],
             "ROC-AUC": r["test"]["roc_auc_negative"],
             "Macro-F1": r["test"]["macro_f1"], "Positive recall": r["test"]["class_recall"]["positive"]} for r in candidates.values()]
    scores = pd.DataFrame(rows)
    chart_metric = st.selectbox("Comparison metric", ["Test accuracy", "ROC-AUC", "Macro-F1", "Positive recall"], key="ml_comparison_metric")
    chart = alt.Chart(scores).mark_bar(cornerRadiusEnd=4).encode(
        x=alt.X("Model:N", sort=list(MODEL_LABELS.values()), title=None), xOffset="Features:N",
        y=alt.Y(f"{chart_metric}:Q", axis=alt.Axis(format=".2f" if chart_metric == "ROC-AUC" else "%"), scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("Features:N", sort=list(FEATURE_LABELS.values())),
        tooltip=["Model", "Features", alt.Tooltip("CV accuracy:Q", format=".2%"),
                 alt.Tooltip("Test accuracy:Q", format=".2%"), alt.Tooltip("ROC-AUC:Q", format=".3f"), alt.Tooltip("Macro-F1:Q", format=".2%")])
    st.altair_chart(chart.properties(height=320), width="stretch")
    st.dataframe(scores.style.format({c: "{:.3f}" if c == "ROC-AUC" else "{:.2%}" for c in scores.columns if c not in {"Model", "Features"}}),
                 hide_index=True, width="stretch")
    st.caption("ROC-AUC is reported on a 0-1 scale across thresholds; the event is negative perceived impact. Model selection remains based on CV accuracy.")
    selected = st.selectbox("Model and feature set", list(candidates), index=list(candidates).index(chosen),
                            format_func=lambda k: f"{MODEL_LABELS[candidates[k]['algorithm']]} / {FEATURE_LABELS[candidates[k]['feature_set']]}",
                            key=f"ml_model_{cohort}")
    record = candidates[selected]
    with st.expander("Probability metrics and model settings"):
        st.json({"selected_parameters": record["selected_parameters"],
                 "ROC-AUC (negative)": record["test"]["roc_auc_negative"],
                 "Average precision (negative)": record["test"]["average_precision_negative"],
                 "Log loss": record["test"]["log_loss"], "Brier (negative)": record["test"]["brier_negative"]})
    render_delivery_evidence()
    features = tuple(record["features"])
    try:
        prepared = RUN_DIR / "prepared_datasets" / f"{cohort}.csv"
        defaults, options = input_defaults(cohort, features, prepared.stat().st_mtime_ns)
    except (OSError, ValueError, KeyError) as exc:
        st.info("Prepared training data is unavailable for input defaults; recorded metrics remain visible."); return
    st.subheader("Try a hypothetical input")
    st.caption("Defaults come from training rows only. External context describes source groups, not measurements of this youth. Predictions are not diagnoses.")
    inputs = dict(defaults)
    inputs["youth_social_media_hours"] = st.slider("School-day social-media hours", 0., 24.,
        min(24., max(0., float(defaults["youth_social_media_hours"]))), .25, key=f"hours_{cohort}")
    for col, label in (("country", "Country code"), ("gender_group", "Gender group")):
        choices = options.get(col) or ["Unknown"]
        inputs[col] = st.selectbox(label, choices, index=choices.index(defaults[col]) if defaults[col] in choices else 0,
                                   key=f"scenario_{cohort}_{col}")
    added = [c for c in HOURS if c in features]
    if added:
        with st.expander("Activity and screen-time inputs", expanded=True):
            for col in added:
                inputs[col] = st.number_input(HOURS[col], min_value=0., max_value=24.,
                    value=min(24., max(0., float(defaults[col]))), step=.25, key=f"value_{selected}_{col}")
            inputs[DELTA] = inputs["youth_total_screen_hours_weekend"] - inputs["youth_total_screen_hours_school_day"]
            st.caption(f"Weekend minus school-day screen time: {inputs[DELTA]:.2f} hours (calculated). Activities may overlap.")
    extra = [c for c in features if c not in {"country", "gender_group", "youth_social_media_hours", DELTA, *HOURS}]
    if extra:
        with st.expander("Youth answers and external group context"):
            for col in extra:
                if col.endswith("_selected"):
                    inputs[col] = int(st.checkbox(col.replace("youth_", "").replace("_selected", ""),
                                      value=bool(defaults[col]), key=f"value_{selected}_{col}"))
                elif col in {"youth_perceived_social_time_code", "youth_primary_social_reason_code"}:
                    choices = options.get(col) or [1.]
                    inputs[col] = st.selectbox(col, choices, index=choices.index(defaults[col]) if defaults[col] in choices else 0,
                                               key=f"value_{selected}_{col}")
                else:
                    inputs[col] = st.number_input(col, value=float(defaults[col]), key=f"value_{selected}_{col}")
    st.caption("Question battery codes retain their source meanings; partially documented item wording is not invented.")
    if st.button("Predict scenario", type="primary"):
        try:
            path = model_path(selected)
            model = fitted_model(selected, path.stat().st_mtime_ns)
            probabilities = model.predict_proba(pd.DataFrame([inputs], columns=features))[0]
            label = ["Positive", "Negative"][int(probabilities.argmax())]
            st.session_state["ml_scenario"] = {"model": selected, "representation": cohort,
                "input_sha256": audit["input_sha256"], "inputs": inputs.copy(), "label": label,
                "probabilities": {"positive": float(probabilities[0]), "negative": float(probabilities[1])}}
        except (OSError, ValueError, RunUnavailable) as exc:
            st.error(f"Prediction unavailable: {exc}")
    scenario = st.session_state.get("ml_scenario")
    if scenario and scenario["model"] == selected and scenario["inputs"] == inputs and scenario.get("input_sha256") == audit["input_sha256"]:
        st.metric("Hypothetical prediction", scenario["label"])
        probabilities = pd.DataFrame({"Label": ["Positive", "Negative"], "Probability": list(scenario["probabilities"].values())})
        st.bar_chart(probabilities.set_index("Label"), horizontal=True)
        question = st.text_input("Ask the local LLM about this prediction", "What does this model prediction mean?")
        if st.button("Explain with the local LLM"):
            context = summary(audit)
            context["experiments"] = {selected: context["experiments"][selected]}
            try:
                with st.spinner("Explaining the recorded V2 prediction..."):
                    st.markdown(generate_answer(evidence(MARTS["youth"], question, ml_summary=context, ml_scenario=scenario)))
            except LocalModelUnavailable as exc:
                st.info(str(exc))
