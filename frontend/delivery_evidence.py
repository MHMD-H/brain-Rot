"""Display generated aggregate evidence and executed notebooks; no fitting on rerun."""
import json
from pathlib import Path

import streamlit as st
from current_run import ROOT, RUN_DIR, RunUnavailable, load_run


def render_delivery_evidence():
    with st.expander("Delivery evidence - figures, reports, CSVs and executed notebooks"):
        directory = RUN_DIR / "evidence"
        manifest = directory / "manifest.json"
        if not manifest.is_file():
            st.info("Generate evidence using testing_evaluation/deliverables.py and scripts/execute_delivery_notebooks.py."); return
        try:
            meta = json.loads(manifest.read_text(encoding="utf-8"))
            audit = load_run()
            if meta["input_sha256"] != audit["input_sha256"] or meta["evaluations"] != len(audit["results"]):
                raise ValueError("Evidence snapshot does not match the current model run.")
        except (OSError, ValueError, KeyError, RunUnavailable):
            st.warning("Regenerate evidence for the current verified model run."); return
        st.caption("Generated from saved held-out predictions and actual notebook execution. No training runs when this page opens.")
        for filename, caption in (
            ("model_comparison.png", "Held-out comparison across model and feature blocks"),
            ("roc_curves.png", "ROC curves for CV-selected models; event = negative perceived impact"),
            ("pr_curves.png", "Precision-recall curves for the same CV-selected models"),
        ):
            path = directory / filename
            if path.is_file():
                st.image(str(path), caption=caption, use_container_width=True)
                st.download_button("Download " + filename, path.read_bytes(), filename, mime="image/png", key="evidence_" + filename)
        choices = {p.name: p for p in directory.iterdir() if p.is_file() and p.suffix in {".csv", ".md", ".html", ".json"}}
        selected = st.selectbox("Evidence file", sorted(choices), key="evidence_download")
        path = choices[selected]
        st.download_button("Download selected evidence", path.read_bytes(), path.name, key="evidence_download_button")
        notebooks = (
            ROOT / "backend/src/eda/final_mart_backup_eda.ipynb",
            ROOT / "backend/src/model/final_mart_prediction/testing_evaluation/model_evaluation.ipynb",
        )
        for path in notebooks:
            if path.is_file():
                data = json.loads(path.read_text(encoding="utf-8"))
                cells = [c for c in data["cells"] if c["cell_type"] == "code"]
                completed = sum(c.get("execution_count") is not None for c in cells)
                st.caption(f"{path.name}: {completed}/{len(cells)} code cells have saved execution counts.")
                st.download_button("Download " + path.name, path.read_bytes(), path.name,
                                   mime="application/x-ipynb+json", key="evidence_notebook_" + path.stem)
        st.caption("A numeric literature benchmark remains pending verified comparable papers; no external performance result is invented.")
