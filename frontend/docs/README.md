# Streamlit interface reference

This folder contains the **small, app-facing reference** for the three-page interface. It is not a replacement for the professor's warehouse evidence in [`docs/PROFESSOR_DELIVERABLES.md`](../../docs/PROFESSOR_DELIVERABLES.md).

- [Mart content contract](MARTS.md): the five choices, population, row grain, measures, and interpretation limits shown in Mart Overview.
- [Model and report contract](MODEL_AND_REPORTS.md): what Cluster Explorer and Ask the Analysis may display and how to handle missing evidence.
- [Three-page concept image](streamlit-pages-concept.png): layout and interaction reference only. Its numbers, chart shapes, cluster labels, and claims are invented design placeholders.

The authoritative source-to-Gold mapping is the [five-view traceability report](../../docs/AGE_COHORT_INTEGRATION_CATALOG.md#professors-five-view-traceability-report-28-november-2026). When that report or a Gold view changes, review this folder and the app's `catalog.py` together. **Markdown in this folder is not loaded automatically at runtime.** The app embeds presentation definitions in `catalog.py`, reads approved Gold aggregates from SQL Server when configured, optionally reads validated aggregate model runs from `local/cluster_runs.json`, and calls a configured local Ollama model for Ask the Analysis.
