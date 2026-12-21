# Final mart — SQL contract and semantic layer

**Version:** V2 revised / 2026-12-12. **Database/view:** `[main-db].gold.v_five_source_final_mart`. **Columns:** 62 (original 55 + seven appended SQL fields). **Deployment:** pending live execution.

## 1. Purpose and scope

Provide a source-aware analytical dataset. The seven additions cover study, messaging, video, gaming and total-screen patterns. Smartphone-derived features have been removed. Original source questions and data are not deleted.

## 2. Inputs and outputs

Source fields already exist in typed FL579 youth Silver. Silver cohort 004 computes seven fields, youth Gold reporting 004 projects them, and final Gold 008 appends them after the unchanged 55-column prefix. The user supplied a complete local V2 export: 23,553 rows / 10,047 youths. Its content matches V1 aside from regenerated surrogate keys; no Python enrichment changed the source CSV. Downstream V2 validation, EDA and model preparation now accept all 62 columns.

## 3. Grain and keys

One final row = youth response x matched CRT tier x interruption task, or a single unmatched scenario. `final_mart_id` is a snapshot row number; `fl579_youth_respondent_id` identifies the youth across scenarios. Added columns do not change JOIN predicates or eligibility. Source youth cohort is 16-18; prior fully matched model cohort was age18 only.

## 4. Catalog and target

[feature_catalog.csv](feature_catalog.csv) defines all 62 fields, including roles, sources, units, ranges, NULL rules and model-use boundaries. [feature_lineage.csv](feature_lineage.csv) traces each field. Binary target semantics are unchanged; V2 models compare 3/35/42 selected input fields, as defined in [the preprocessing protocol](../../../../backend/src/model/final_mart_prediction/preprocessing/V2_PROTOCOL.md).

Gold Q7: 1 very positive, 2 rather positive, 3 neutral, 4 rather negative, 5 very negative. The previous binary experiment grouped 1/2 vs 4/5 and excluded 3, but the warehouse does not remap Q7. IDs, support counts and source-match flags remain diagnostics rather than approved supervised features.

## 5. Semantic definitions

| Metric | Definition / denominator |
|---|---|
| scenario_rows | COUNT final rows; scenarios are not independent people |
| distinct_youth | COUNT DISTINCT source youth ID |
| full_match_youth | Distinct youths with all four source match flags set |
| activity hours | Source-specific typical Monday-Friday duration; activities can overlap |
| screen delta | Typical weekend-day total screen hours minus school-day total screen hours |
| Q7 distribution | One stable response per youth; report neutral/unknown/missing separately |
| model Accuracy / Macro F1 | Youth-level classification scores, after averaging scenario probabilities where applicable; record the V1/V2 run and cohort |

Screen time is not equivalent to social-media time. Weights are preserved in source marts but the previous local results are unweighted. Independent source-group means are not measurements on the same youth.

## 6. Validation

Run [009_validate_final_mart_features.sql](../../009_validate_final_mart_features.sql) after deployment. It checks 62-column schema, valid added durations, signed screen delta with NULL propagation and scenario-ID uniqueness. Also run source/key/FK validators and compare pre/post row counts, distinct youths, group coverage and scenario multiplicity. [VALIDATION.md](VALIDATION.md) records the pending live boundary.

## 7. Deployment and export

Apply Silver FL579 004, Gold FL579 004, final Gold 008 and validation 009 in that order. See [RUNBOOK.md](../../../docs/RUNBOOK.md). Named headers are preferred; the supplied local V2 file is headerless and validated using the explicit 62-column order. V1 and V2 loaders are separate; do not silently send V2 to a V1 consumer.

## 8. Limits

No current live SQL reconciliation is claimed. Local V2 quality checks and downstream modeling are separate evidence from database validation. Existing independent-cohort matching assumptions remain in [INTEGRATION.md](INTEGRATION.md). Model-prepared local CSVs are ignored outputs, not changes to warehouse source data.
