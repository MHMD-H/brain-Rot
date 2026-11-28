# Contract for Cluster Explorer and Ask the Analysis

## Cluster Explorer

Each validated model run belongs to **one mart and one source view**. Show its run ID, validation reference, selected features, preprocessing, evaluation metrics, cluster sizes, and aggregate profiles. Do not show a cluster chart or interpretation until these outputs exist. A missing run is an informative empty state, not an invitation to invent example clusters. Do not treat source IDs, person IDs, survey weights, or assigned experimental conditions as interchangeable behavioral features.

The current Streamlit integration point is a local `frontend/local/cluster_runs.json` file containing aggregate runs only. The optional file is ignored by Git and must match the mart key and source view with `validation_status: "validated"`. The app code is the runtime contract for the exact JSON keys. Never place respondent-level rows, embeddings, raw survey data, or credentials in this file.

## Ask the Analysis and reports

- Pass the selected mart's verified definitions, limitations, and relevant validated **aggregate** results to the local LLM. Identify which source view and model run support each answer. A selected cluster narrows the profile context to that cluster; All clusters includes every profile.
- Distinguish a result supported by a numerical aggregate from a definition-only explanation. When evidence is missing, say what is missing. Never infer causation from survey associations, imply a parent/youth respondent match, assign an age to the experiment, or convert internet-use frequency into hours.
- Reports should include the question, source/mart, population/grain, measures and units, model run if present, answer, limitations, and provenance. Make them readable and downloadable.
- Generate Report calls the configured loopback Ollama endpoint. A failed or timed-out call clears the current report and displays an error; an old report is hidden when the question, run, or cluster changes. A model response is an interpretation requiring review, not a new measurement.

See the [Gold feature descriptions](../../docs/AGE_COHORT_INTEGRATION_CATALOG.md#gold-measures-and-proposed-mining-features) and [professor evidence status](../../docs/PROFESSOR_DELIVERABLES.md) when preparing a model or report.
