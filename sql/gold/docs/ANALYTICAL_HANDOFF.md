# EDA, model and dashboard handoff

**Version:** Current V2 warehouse and downstream experiments. **Status:** complete local export verified; offline EDA executed; three all-youth representation protocol implemented. Live SQL reconciliation remains pending.

## 1. Purpose and scope

Explain the warehouse-to-model handoff. V2 compares the seven new fields in explicit feature blocks. Improvement must be read per cohort/algorithm from the recorded CV and test results, not assumed for all models.

## 2. EDA inputs and outputs

`backend/src/eda/run_eda.py` reads the final and five source Gold views and writes aggregate tables, PNG figures and a Markdown report. The historical 2026-12-02 SQL EDA reported 30,543 final rows; the historical V1 local export represents 23,553 rows / 10,047 youths. These are different snapshots; do not mix denominators.

`backend/src/eda/final_mart_v2_eda.py` and the updated backup Notebook validate the 62-column offline export. Executed outputs separate scenario and unique-youth grains, full/incomplete linkage, repetition, missingness, demographics, activity hours and Q7. Notebook code cells ran locally; this is not an end-to-end Colab warehouse workflow. Descriptive EDA never supplies fitted preprocessing statistics to supervised training.

## 3. Supervised data contract

Current V2 training is `backend/src/model/final_mart_prediction/training/train_final_mart_v2.py`. Models are binary Ordinal Logistic, XGBoost and CatBoost. Binary labels remain positive Q7 1/2 vs negative 4/5; neutral/missing excluded. The complete binary population has 6,579 youths / 15,161 scenarios; fully matched has 2,367 age18 youths / 10,526 scenarios.

V2 feature blocks are baseline 3, expanded youth 35, and integrated 42. See [the exact V2 protocol](../../../backend/src/model/final_mart_prediction/preprocessing/V2_PROTOCOL.md).

## 4. Preprocessing, split and evaluation

All scenarios are compared to two one-row-per-youth variants: distinct-unit means and one intact source scenario without averaging. All include full/incomplete linkage. Stable answers retain one value; cognition means count distinct CRT groups and interruption means distinct group/task units. Intact-row selection uses a target-independent seed-42 hash of original youth ID / CRT group / task. Shared respondent outer/CV assignments stay unchanged. Median/one-hot remains fold-local; only ordinal adds scaling and the original hours spline. Scenario evaluation averages probabilities per youth; training retains existing row weighting. Single-row variants remove unequal multiplicity. Inverse-scenario weighting is not implemented.


To isolate external context, compare expanded youth fields against identical youth fields plus external summaries on the same cohort/split. The delivery evidence includes these paired comparisons and conditional bootstrap intervals.

## 5. Actual recorded results

The [V2 report](../../../docs/FINAL_ANALYSIS_V2.md) records the current 27-comparison
design (three all-youth representations x three feature sets x three algorithms).
All share the same training and test youths. Compare CV-selected candidates;
the maximum observed test score is not a selection rule. Saved-model acceptance
checks accompany the completed results. All 27 saved pipelines reproduce their
recorded predictions/metrics, all prepared CSV values match their reconstructed
frames, all 9 final ordinal fits converged, and sixteen current-workflow automated tests pass.



## 6. Dashboard and LLM

`frontend/app.py` provides Mart Overview, EDA Report, Ask the Analysis and Machine Learning. The current interface reads the V2 audit/source fingerprint, all three all-youth representations and the 27 saved evaluations. Hypothetical prediction uses the selected saved V2 pipeline and defaults from training rows only; activity inputs and the signed screen-time difference are supported. Obsolete artifacts and historical trainers have been removed from the active project.

Live Gold charts require validated read-only SQL connectivity. Model pages require trusted fitted artifacts and corresponding audit files. Ollama receives allowlisted aggregate definitions/results and hypothetical predictions, not respondent-level rows; it does not train the models. Test missing SQL/model/CSV/LLM states and input code/range validity before presenting the app.

## 7. Execution evidence

SQL projection and static checks are documented in [VALIDATION.md](final_mart/VALIDATION.md). The complete local V2 input is 23,553 scenarios / 10,047 youths / 62 columns, with its hash retained in every run. Prepared cohort CSVs, assignments, CV candidates, predictions, metrics and pipelines are local under `testing_evaluation/v2_run/`. Notebook code cells ran successfully; ten automated tests passed, including historical split membership and transformation equivalence. See [RUNBOOK.md](../../docs/RUNBOOK.md) and [the mart contract](final_mart/README.md).

## 8. Paper and delivery boundary

The paper should reference actual executed Notebook-generated tables and figures from the chosen snapshot. Literature must cover each actual dataset, with provenance and version differences stated. Mendeley source identity, incomplete question labels and external tier matches remain limitations. The paper draft is outside the implementation changes in this task; no AI-authored manuscript text was added.

## Delivery evidence

The [evaluation guide](../../../backend/src/model/final_mart_prediction/testing_evaluation/README.md) links executed EDA/evaluation notebooks, PNG figures, catalogs, full metrics, paired feature-block comparisons and interpretation limits. The frontend exposes these downloads. The literature numeric benchmark is still marked pending; no unverified paper score is reported.
