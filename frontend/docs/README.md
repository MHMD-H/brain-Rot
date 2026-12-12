# Streamlit interface reference

This folder contains the **small, app-facing reference**. The current app has four pages; warehouse contracts and evidence live in the [canonical deliverables](../../sql/docs/DELIVERABLES.md). Offline EDA and machine-learning pages now consume the complete V2 export and its 27 verified model evaluations; see [the analytical handoff](../../sql/gold/docs/ANALYTICAL_HANDOFF.md).

- [Mart content contract](MARTS.md): the five choices, population, row grain, measures, and interpretation limits shown in Mart Overview.
- [EDA and report contract](EDA_AND_REPORTS.md): how the EDA page and Ask the Analysis handle evidence and missing data.

The authoritative source-to-Gold mapping is the [five-view traceability report](../../sql/gold/docs/final_mart/INTEGRATION.md). When a Gold view changes, review this folder and the app's `catalog.py` together. The app reads approved Gold aggregates from SQL Server, displays the generated EDA report, and calls a configured local Ollama model for Ask the Analysis.
