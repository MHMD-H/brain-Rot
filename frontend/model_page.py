"""Local, interactive binary Q7 model comparison and scenario inference."""

import json
import hashlib
import sys
from pathlib import Path

import joblib
import altair as alt
import pandas as pd
import streamlit as st
from catalog import MARTS
from llm_service import LocalModelUnavailable, evidence, generate_answer

ROOT = Path(__file__).parents[1]
MODEL_ROOT = ROOT / "backend/src/model/final_mart_prediction"
REPORT = MODEL_ROOT / "testing_evaluation/final_run/run_audit.json"
ARTIFACTS = MODEL_ROOT / "training/final_models"


@st.cache_data
def input_defaults(path):
    sys.path.insert(0, str(MODEL_ROOT))
    from preprocessing.final_mart_v1 import load_final_mart
    loader, frame, _ = load_final_mart(path)
    matched, _ = loader.select_cohort(frame)
    defaults = {column: (float(matched[column].median()) if pd.api.types.is_numeric_dtype(matched[column])
                     else str(matched[column].dropna().mode().iloc[0]))
            for column in matched if matched[column].notna().any()}
    countries = sorted(matched["country"].dropna().astype(str).unique().tolist())
    return defaults, countries


@st.cache_resource
def fitted_model(name):
    return joblib.load(ARTIFACTS / f"{name}.joblib")


def safe_summary():
    if not REPORT.is_file():
        return None
    audit = json.loads(REPORT.read_text(encoding="utf-8"))
    source = ROOT.parent / "converted/final-mart-V1.csv"
    if source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest() != audit["input_sha256"]:
        return None
    return {"source": "final-mart-V1.csv", "eligible_youth": audit["eligible_youth"],
            "test_youth": audit["test_youth"], "target": "Q7 positive (1/2) versus negative (4/5); neutral excluded",
            "selection_metric": audit["selection_metric"],
            "experiments": {name: {"features": result["features"],
                                   "test": {key: result["youth_test"][key] for key in
                                            ("accuracy", "macro_f1", "class_recall", "support")}}
                            for name, result in audit["experiments"].items()}}


def render():
    st.title("Machine learning · Q7")
    st.caption("Local final-mart-V1.csv · one youth vote after averaging repeated scenario probabilities · group-disjoint evaluation")
    summary = safe_summary()
    if not summary:
        st.info("The final three-model run is missing or the local V1 CSV has changed. Rerun training/train_final_mart_v1.py and rebuild the report.")
        return
    rows = []
    for name, data in summary["experiments"].items():
        metrics = data["test"]
        algorithm, feature_set = name.rsplit("_baseline", 1)[0], "Baseline" if name.endswith("baseline") else "Priority 2"
        if feature_set != "Baseline":
            algorithm = name.split("_priority2_integrated", 1)[0]
        rows.append({"Model": algorithm.replace("_", " ").title(), "Features": feature_set,
                     "Accuracy": metrics["accuracy"],
                     "Macro F1": metrics["macro_f1"], "Positive recall": metrics["class_recall"]["positive"],
                     "Negative recall": metrics["class_recall"]["negative"]})
    scores = pd.DataFrame(rows)
    bars = alt.Chart(scores).mark_bar(cornerRadiusEnd=4).encode(
        x=alt.X("Model:N", sort=["Ordinal Logistic", "Xgboost", "Catboost"], title=None),
        xOffset="Features:N", y=alt.Y("Accuracy:Q", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("Features:N", scale=alt.Scale(domain=["Baseline", "Priority 2"],
                                                        range=["#a9bdc9", "#087f8c"])),
        tooltip=["Model", "Features", alt.Tooltip("Accuracy:Q", format=".1%"),
                 alt.Tooltip("Macro F1:Q", format=".1%")])
    st.altair_chart(bars.properties(height=310, title="Held-out accuracy by feature set"), width="stretch")
    st.dataframe(scores.style.format({key: "{:.1%}" for key in ("Accuracy", "Macro F1", "Positive recall", "Negative recall")}),
                 hide_index=True, width="stretch")
    selected = st.selectbox("Model and features", list(summary["experiments"]))
    result = summary["experiments"][selected]
    try:
        defaults, countries = input_defaults(str(ROOT.parent / "converted/final-mart-V1.csv"))
    except (FileNotFoundError, ValueError, IndexError):
        st.info("The local V1 CSV is needed for aggregate input defaults. Model metrics remain available above.")
        return
    st.subheader("Try an input scenario")
    st.caption("These inputs are hypothetical. Source-group averages describe matched groups, not measurements of one FL579 youth.")
    features = result["features"]
    inputs = {key: defaults.get(key) for key in features}
    inputs["youth_social_media_hours"] = st.slider("School-day social-media hours", 0.0, 12.0,
                                                       min(12.0, float(defaults.get("youth_social_media_hours", 2.0))), 0.25)
    st.caption("0–12 hours covers more than 99% of the fully matched V1 scenario rows; the training data may include higher values.")
    inputs["country"] = st.selectbox("Country code", countries,
                                     index=countries.index(defaults["country"]) if defaults.get("country") in countries else 0)
    inputs["gender_group"] = st.selectbox("Gender group", ["female", "male"],
                                          index=0 if defaults.get("gender_group") == "female" else 1)
    extra = [key for key in features if key not in {"youth_social_media_hours", "country", "gender_group"}]
    if extra:
        with st.expander("Edit integrated group summaries and youth answers"):
            for key in extra:
                inputs[key] = st.number_input(key, value=float(defaults.get(key, 0.0)), key=f"input_{selected}_{key}")
    if st.button("Predict scenario", type="primary"):
        model = fitted_model(selected)
        probabilities = model.predict_proba(pd.DataFrame([inputs], columns=features))[0]
        label = ["Positive", "Negative"][int(probabilities.argmax())]
        st.metric("Model prediction", label)
        prob_frame = pd.DataFrame({"Label": ["Positive", "Negative"], "Probability": probabilities})
        chart = alt.Chart(prob_frame).mark_bar(cornerRadiusEnd=5).encode(
            y=alt.Y("Label:N", sort=["Positive", "Negative"], title=None),
            x=alt.X("Probability:Q", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
            color=alt.Color("Label:N", scale=alt.Scale(domain=["Positive", "Negative"],
                                                         range=["#087f8c", "#c47464"]), legend=None),
            tooltip=["Label", alt.Tooltip("Probability:Q", format=".1%")])
        st.altair_chart(chart.properties(height=130, title="Predicted probabilities"), width="stretch")
        st.session_state["ml_scenario"] = {"model": selected, "inputs": inputs.copy(), "label": label,
                                            "probabilities": {"positive": float(probabilities[0]),
                                                              "negative": float(probabilities[1])}}
    scenario = st.session_state.get("ml_scenario")
    if scenario and scenario["model"] == selected and scenario["inputs"] == inputs:
        question = st.text_input("Ask the local LLM about this prediction", "What does this model prediction mean?")
        if st.button("Explain with the local LLM"):
            try:
                st.markdown(generate_answer(evidence(MARTS["youth"], question,
                                                     ml_summary=summary, ml_scenario=scenario)))
            except LocalModelUnavailable as exc:
                st.info(str(exc))
