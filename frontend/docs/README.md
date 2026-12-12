# Streamlit interface reference

This folder contains the **small, app-facing reference**. The current app has five pages; warehouse contracts and evidence live in the [canonical deliverables](../../sql/docs/DELIVERABLES.md). The new V2 export does not silently replace the frontend's historical V1 model/data paths; see [the analytical handoff](../../sql/gold/docs/ANALYTICAL_HANDOFF.md).

- [Mart content contract](MARTS.md): the five choices, population, row grain, measures, and interpretation limits shown in Mart Overview.
- [EDA and report contract](EDA_AND_REPORTS.md): how the EDA page and Ask the Analysis handle evidence and missing data.
- [Final-mart clustering run](../../backend/src/model/youth_clustering/README.md): the fourth page's local aggregate model summary, scoring, and limits.
- [Three-page concept image](streamlit-pages-concept.png): layout and interaction reference only. Its numbers, chart shapes, cluster labels, and claims are invented design placeholders.

The authoritative source-to-Gold mapping is the [five-view traceability report](../../sql/gold/docs/final_mart/INTEGRATION.md). When a Gold view changes, review this folder and the app's `catalog.py` together. The app reads approved Gold aggregates from SQL Server, displays the generated EDA report, and calls a configured local Ollama model for Ask the Analysis.
