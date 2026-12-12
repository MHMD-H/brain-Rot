# Final mart — SQL contract and semantic layer

**Version:** V2 revised / 2026-12-12. **Database/view:** `[main-db].gold.v_five_source_final_mart`. **Columns:** 62 (original 55 + seven appended SQL fields). **Deployment:** pending live execution.

## 1. Purpose and scope

Provide a source-aware analytical dataset. The seven additions cover study, messaging, video, gaming and total-screen patterns. Smartphone-derived features have been removed. Original source questions and data are not deleted.

## 2. Inputs and outputs

Source fields already exist in typed FL579 youth Silver. Silver cohort 004 computes seven fields, youth Gold reporting 004 projects them, and final Gold 008 appends them after the unchanged 55-column prefix. The user runs SQL and exports the final view; no Python merge, local regenerated CSV or loader/schema adaptation is part of this revision.

## 3. Grain and keys

One final row = youth response x matched CRT tier x interruption task, or a single unmatched scenario. `final_mart_id` is a snapshot row number; `fl579_youth_respondent_id` identifies the youth across scenarios. Added columns do not change JOIN predicates or eligibility. Source youth cohort is 16-18; prior fully matched model cohort was age18 only.

## 4. Catalog and target

[feature_catalog.csv](feature_catalog.csv) defines all 62 fields, including roles, sources, units, ranges, NULL rules and model-use boundaries. [feature_lineage.csv](feature_lineage.csv) traces each field. The existing model's target and selected inputs remain unchanged.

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
| model Accuracy / Macro F1 | Historical youth-level classification scores, not new-feature results |

Screen time is not equivalent to social-media time. Weights are preserved in source marts but the previous local results are unweighted. Independent source-group means are not measurements on the same youth.

## 6. Validation

Run [009_validate_final_mart_features.sql](../../009_validate_final_mart_features.sql) after deployment. It checks 62-column schema, valid added durations, signed screen delta with NULL propagation and scenario-ID uniqueness. Also run source/key/FK validators and compare pre/post row counts, distinct youths, group coverage and scenario multiplicity. [VALIDATION.md](VALIDATION.md) records the pending live boundary.

## 7. Deployment and export

Apply Silver FL579 004, Gold FL579 004, final Gold 008 and validation 009 in that order. See [RUNBOOK.md](../../../docs/RUNBOOK.md). Export the view with named columns only after validation. The existing preprocessing/loader is still the original 55-column consumer; adapting the downstream model to a new export is intentionally outside this change.

## 8. Limits

No current SQL deployment, row-count reconciliation, retraining or accuracy gain is claimed. Existing independent-cohort matching assumptions remain in [INTEGRATION.md](INTEGRATION.md). No new respondent-level export is generated in this revision.
