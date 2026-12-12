# EDA, model and dashboard handoff

**Version:** V2 warehouse / V1 fitted experiments. **Status:** SQL features defined; user export pending; models and preprocessing unchanged.

## 1. Purpose and scope

Explain what analytical results actually exist and how the warehouse is handed to downstream code. The seven new fields are candidate predictors. No claim that they improve Accuracy has been measured.

## 2. EDA inputs and outputs

`backend/src/eda/run_eda.py` reads the final and five source Gold views and writes aggregate tables, PNG figures and a Markdown report. The historical 2026-12-02 SQL EDA reported 30,543 final rows; the historical V1 local export represents 23,553 rows / 10,047 youths. These are different snapshots; do not mix denominators.

The existing backup Notebook and loader have been restored to their original tracked versions. They are not adapted to the new 62-column export. The user will run the warehouse and choose a downstream adaptation separately. No fresh executed Notebook or end-to-end Colab workflow is claimed.

## 3. Supervised data contract

Current training is `backend/src/model/final_mart_prediction/training/train_final_mart_v1.py`. Models are Ordinal Logistic with two ordered classes, XGBoost and CatBoost. Historical binary labels are positive Q7 1/2 vs negative 4/5; neutral excluded. Fully matched V1 sample: 2,367 distinct age18 youths / 10,526 scenarios; 1,893 train and 474 test youths.

Baseline uses hours/country/gender. Historical Priority 2 uses those plus 25 additional youth answers and seven external summaries (35 source columns total). V2 adds seven warehouse columns but does not alter either fitted contract. Reusing a saved V1 model with 35 selected fields is not retraining it on V2 candidate fields.

## 4. Preprocessing, split and evaluation

Split by youth before fitting preprocessing. Keep all scenarios for a youth together in outer and CV splits; fit imputation/encoding/scaling inside training folds. Existing evaluation averages scenario probabilities and gives one vote per youth, but fitting uses repeated rows unweighted. New analysis should explicitly compare one-row or inverse-scenario weighting policies.


To isolate external context, compare youth-only expanded vs identical youth fields plus external summaries on the same cohort/split, then add new candidate fields as a separately defined block. Historical Ablation uses a different split from the final run and must be labeled independently.

## 5. Actual recorded results

The retained [V1 results report](../../../docs/FINAL_ANALYSIS.md) records held-out Accuracy 60.76/69.83% for Ordinal baseline/integrated, 61.81/71.10% for XGBoost, and 59.92/71.94% for CatBoost; CatBoost integrated Macro F1 is 70.71%. These are local-export results, not current SQL-reconciled scores or V2 results.

Current K-Means implementation uses in-sample scenario clustering, not held-out accuracy: baseline K2 Silhouette .346; linkage-flag K2 .476; historical chosen-eleven integrated K4 .316. Inclusion of match flags makes linkage separation partly built in. Do not call these supervised prediction scores or mix them with a different 35-column K5 run.

## 6. Dashboard and LLM

`frontend/app.py` provides Mart Overview, EDA Report, Ask the Analysis, Youth Clusters and Machine Learning. The existing frontend still references the historical V1 CSV/artifacts by its documented paths; the V2 file does not silently replace them. Update frontend configuration only with a separately reconciled data/model handoff.

Live Gold charts require validated read-only SQL connectivity. Model pages require trusted fitted artifacts and corresponding audit files. Ollama receives allowlisted aggregate definitions/results and hypothetical predictions, not respondent-level rows; it does not train the models. Test missing SQL/model/CSV/LLM states and input code/range validity before presenting the app.

## 7. Execution evidence

SQL projection and documentation static checks are documented in [VALIDATION.md](final_mart/VALIDATION.md). The prior V1 models and scores were not re-run. See [RUNBOOK.md](../../docs/RUNBOOK.md) for source/export/schema handling and [FINAL_MART.md](final_mart/README.md) for target semantics.

## 8. Paper and delivery boundary

The paper should reference actual executed Notebook-generated tables and figures from the chosen snapshot. Literature must cover each actual dataset, with provenance and version differences stated. Mendeley source identity, incomplete question labels and external tier matches remain limitations. The paper draft is outside the implementation changes in this task; no AI-authored manuscript text was added.
