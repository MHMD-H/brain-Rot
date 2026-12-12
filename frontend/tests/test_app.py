"""Navigation and evidence contract for the classification-only interface."""
import sys
import json
import io
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"
if str(FRONTEND) not in sys.path:
    sys.path.insert(0, str(FRONTEND))

from catalog import MARTS
from llm_service import evidence
from llm_service import generate_answer
from streamlit.testing.v1 import AppTest
from current_run import AUDIT, COHORTS, cv_choice, load_run, summary


def test_evidence_contains_only_mart_and_classification_context():
    summary = {"accuracy": .7, "test_youth": 100}
    context = evidence(MARTS["youth"], "Explain the evaluation", ml_summary=summary)
    assert set(context) == {
        "selected_mart", "gold_source_view", "research_question", "population",
        "age_scope", "grain", "measures", "limitations", "gold_descriptive_aggregates",
        "current_binary_ml_run", "hypothetical_model_prediction", "question",
    }
    assert context["current_binary_ml_run"] == summary
    assert context["gold_descriptive_aggregates"] == []


def test_all_four_pages_render_without_sql_or_llm_calls(monkeypatch):
    monkeypatch.setenv("BRAIN_ROT_GOLD_VALIDATED", "0")
    monkeypatch.setenv("BRAIN_ROT_LLM_URL", "")
    app = AppTest.from_file(str(FRONTEND / "app.py"), default_timeout=45).run()
    assert not app.exception, [e.message for e in app.exception]
    pages = ["Mart Overview", "EDA Report", "Ask the Analysis", "Machine Learning"]
    assert app.radio[0].options == pages
    for page in pages[1:]:
        app.radio[0].set_value(page).run()
        assert not app.exception, (page, [e.message for e in app.exception])
        assert app.session_state["page"] == page


@pytest.mark.skipif(not AUDIT.exists(), reason="Local V2 artifacts unavailable")
def test_current_summary_uses_exact_v2_results_without_private_rows():
    audit = load_run()
    context = summary(audit)
    assert len(context["experiments"]) == 27
    assert context["source"] == "final-mart-V2.csv"
    assert set(context["representations"]) == set(COHORTS)
    assert "input_path" not in json.dumps(context)
    assert "fl579_youth_respondent_id" not in json.dumps(context)
    for cohort, name in context["cv_selected_runs"].items():
        assert name == cv_choice(audit, cohort)
        assert context["experiments"][name]["test"]["accuracy"] == pytest.approx(audit["results"][name]["test"]["accuracy"], abs=1e-6)
        assert context["experiments"][name]["test"]["roc_auc"] == pytest.approx(audit["results"][name]["test"]["roc_auc_negative"], abs=1e-6)
        assert context["cv_selected_evaluations"][cohort]["test_roc_auc"] == audit["results"][name]["test"]["roc_auc_negative"]


def test_local_llm_receives_v2_evidence_and_parses_structured_response(monkeypatch):
    monkeypatch.setenv("BRAIN_ROT_LLM_URL", "http://127.0.0.1:11434")
    monkeypatch.setenv("BRAIN_ROT_LLM_MODEL", "test-local")
    captured = {}

    class FakeOpener:
        def open(self, request, timeout):
            captured["url"] = request.full_url
            captured["payload"] = json.loads(request.data)
            fields = {"direct_answer": "Recorded V2 test accuracy is 76.39%.",
                      "evidence_basis": "The supplied CV-selected record.",
                      "missing_evidence": "No causal effect is established."}
            return io.BytesIO(json.dumps({"message": {"content": json.dumps(fields)}}).encode())

    monkeypatch.setattr("llm_service.urllib.request.build_opener", lambda *args: FakeOpener())
    context = evidence(MARTS["youth"], "Explain V2", ml_summary={"source": "final-mart-V2.csv"})
    answer = generate_answer(context)
    assert "76.39%" in answer
    assert captured["url"] == "http://127.0.0.1:11434/api/chat"
    assert captured["payload"]["options"]["num_ctx"] == 8192
    forwarded = json.loads(captured["payload"]["messages"][1]["content"])
    assert forwarded["current_binary_ml_run"]["source"] == "final-mart-V2.csv"


@pytest.mark.skipif(not AUDIT.exists(), reason="Local V2 artifacts unavailable")
def test_integrated_inference_for_all_three_representations(monkeypatch):
    monkeypatch.setenv("BRAIN_ROT_GOLD_VALIDATED", "0")
    monkeypatch.setenv("BRAIN_ROT_LLM_URL", "")
    app = AppTest.from_file(str(FRONTEND / "app.py"), default_timeout=60).run()
    app.radio[0].set_value("Machine Learning").run()
    for cohort in COHORTS:
        app.selectbox(key="ml_cohort").set_value(cohort).run()
        audit = load_run()
        expected_recall = max(r["test"]["class_recall"]["positive"] for r in audit["results"].values() if r["cohort"] == cohort)
        metric = next(m for m in app.metric if m.label == "Highest positive recall")
        assert metric.value == f"{expected_recall:.2%}"
        table = app.dataframe[0].value
        assert len(table) == 9 and "Negative recall" not in table.columns
        assert "ROC-AUC" in table.columns
        expected_auc = [r["test"]["roc_auc_negative"] for r in audit["results"].values() if r["cohort"] == cohort]
        assert table["ROC-AUC"].tolist() == pytest.approx(expected_auc)
        selected_auc = audit["results"][cv_choice(audit, cohort)]["test"]["roc_auc_negative"]
        assert next(m for m in app.metric if m.label == "CV-selected ROC-AUC").value == f"{selected_auc:.3f}"
        app.selectbox(key="ml_comparison_metric").set_value("ROC-AUC").run()
        selected = f"{cohort}__catboost__integrated"
        app.selectbox(key=f"ml_model_{cohort}").set_value(selected).run()
        next(button for button in app.button if button.label == "Predict scenario").click().run()
        assert not app.exception, (cohort, [e.message for e in app.exception])
        prediction = app.session_state["ml_scenario"]
        assert prediction["model"] == selected and prediction["representation"] == cohort
        assert len(prediction["inputs"]) == 42
        assert sum(prediction["probabilities"].values()) == pytest.approx(1.)
        inputs = prediction["inputs"]
        assert inputs["youth_screen_weekend_minus_schoolday_hours"] == pytest.approx(
            inputs["youth_total_screen_hours_weekend"] - inputs["youth_total_screen_hours_school_day"])


@pytest.mark.skipif(not (AUDIT.parent / "evidence/manifest.json").exists(), reason="Generated evidence unavailable")
def test_delivery_evidence_and_executed_notebooks_match_current_design():
    manifest = json.loads((AUDIT.parent / "evidence/manifest.json").read_text(encoding="utf-8"))
    assert manifest["evaluations"] == 27 and manifest["model_fitting_performed"] is False
    for name in ("model_comparison.png", "roc_curves.png", "pr_curves.png"):
        assert (AUDIT.parent / "evidence" / name).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    for path in (ROOT / "backend/src/eda/final_mart_backup_eda.ipynb",
                 AUDIT.parents[1] / "model_evaluation.ipynb"):
        book = json.loads(path.read_text(encoding="utf-8"))
        cells = [c for c in book["cells"] if c["cell_type"] == "code"]
        assert all(c.get("execution_count") and c.get("outputs") for c in cells)
        assert not any(o["output_type"] == "error" for c in cells for o in c["outputs"])
