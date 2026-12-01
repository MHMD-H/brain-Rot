# Streamlit interface reference

This folder contains the **small, app-facing reference** for the four-page interface. It is not a replacement for the professor's warehouse evidence in [`docs/PROFESSOR_DELIVERABLES.md`](../../docs/PROFESSOR_DELIVERABLES.md).

- [Mart content contract](MARTS.md): the five choices, population, row grain, measures, and interpretation limits shown in Mart Overview.
- [EDA and report contract](EDA_AND_REPORTS.md): how the EDA page and Ask the Analysis handle evidence and missing data.
- [Final-mart clustering run](../../backend/src/model/youth_clustering/README.md): the fourth page's local aggregate model summary, scoring, and limits.
- [Three-page concept image](streamlit-pages-concept.png): layout and interaction reference only. Its numbers, chart shapes, cluster labels, and claims are invented design placeholders.

The authoritative source-to-Gold mapping is the [five-view traceability report](../../docs/AGE_COHORT_INTEGRATION_CATALOG.md#professors-five-view-traceability-report-28-november-2026). When a Gold view changes, review this folder and the app's `catalog.py` together. The app reads approved Gold aggregates from SQL Server, displays the generated EDA report, and calls a configured local Ollama model for Ask the Analysis.
