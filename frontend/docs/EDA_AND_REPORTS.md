# EDA Report and Ask the Analysis

The EDA page reads the V2 source path declared in the current model audit, validates all 62 columns, and displays interactive respondent/scenario distributions. It includes activity times, repetition, demographics and source-linkage filters. Downloadable executed EDA lives under `backend/src/eda/output/final_v2/`; the current classification report is `docs/FINAL_ANALYSIS_V2.md`. Missing or changed inputs produce an explicit state.

The EDA report separates source respondent counts from final-mart rows because the group joins can repeat youth records. Source IDs cannot identify the same person across independent studies. The age/hour scatter visualizes coverage; it does not establish a causal association.

Ask the Analysis sends reviewed mart definitions, available aggregate Gold results and compact V2 classification evidence to local Ollama. CV-selected records are supplied explicitly for all three representations; raw rows, source IDs and credentials are excluded. Prediction explanations use the selected V2 pipeline's hypothetical inputs and probabilities. The answer cannot establish causation or fill missing evidence. The JSON response separates direct answer, evidence basis and missing evidence; local-service failures are shown without invented answers.
