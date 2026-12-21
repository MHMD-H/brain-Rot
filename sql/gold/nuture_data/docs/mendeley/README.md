# Independent Mendeley cognitive survey — Gold

**Contract version:** 2026-12-12 / Final Mart V2. **Database:** `[main-db]`.

## 1. Purpose and scope

Publish explicitly grained analytical facts, dimensions and reporting views.

**Source:** Local mendeley_data.csv.csv; original publication / dataset DOI unresolved. **Access / provenance:** Unresolved: do not attribute this file to Feng 2026 or the interruption experiment.

## 2. Inputs and outputs

Files: `mendeley_data.csv.csv; 12 original fields; historical SHA-256 47bc18022fb4e59c184105dd445bddb12cd2e68232ca0600dbc401f00df1b037`.

Objects: `gold.dim_nature_mendeley_respondent; gold.fact_nature_mendeley_cognition; gold.v_nature_mendeley_memory_task_mart`.

| Object declared by relevant scripts | Kind | SQL definition |
|---|---|---|
| gold.nature_build_log | TABLE | sql/gold/nuture_data/001_create_nature_gold_tables.sql |
| gold.dim_nature_participant | TABLE | sql/gold/nuture_data/001_create_nature_gold_tables.sql |
| gold.dim_nature_task_phase | TABLE | sql/gold/nuture_data/001_create_nature_gold_tables.sql |
| gold.dim_nature_mendeley_respondent | TABLE | sql/gold/nuture_data/001_create_nature_gold_tables.sql |
| gold.fact_nature_task_performance | TABLE | sql/gold/nuture_data/001_create_nature_gold_tables.sql |
| gold.fact_nature_mendeley_cognition | TABLE | sql/gold/nuture_data/001_create_nature_gold_tables.sql |
| gold.build_nature_gold | PROCEDURE | sql/gold/nuture_data/002_build_nature_gold.sql |
| gold.validate_nature_gold | PROCEDURE | sql/gold/nuture_data/003_validate_nature_gold.sql |
| gold.v_nature_mendeley_age_18 | VIEW | sql/gold/nuture_data/004_age_cohort_views.sql |
| gold.v_nature_mendeley_memory_task_mart | VIEW | sql/gold/nuture_data/004_age_cohort_views.sql |
| gold.v_nature_experiment_pre_post | VIEW | sql/gold/nuture_data/004_age_cohort_views.sql |
| gold.v_nature_interruption_paired | VIEW | sql/gold/nuture_data/004_age_cohort_views.sql |
| gold.v_nature_interruption_paired_summary | VIEW | sql/gold/nuture_data/004_age_cohort_views.sql |
| gold.v_nature_interruption_rt_bands | VIEW | sql/gold/nuture_data/004_age_cohort_views.sql |

## 3. Grain, keys and population

**Source grain:** one independent survey respondent. **Business key:** ID -> participant_id; no relationship to experiment folder_id.

**Analytical cohort:** age 18 only for final-mart context; all valid ages retained in full Silver/Gold.

## 4. Transformation and missing-value rules

1. Respondent dimension and cognition fact join on respondent_sk; cohort view further joins by participant_id to retain valid age-18 responses.
2. Group by age, gender, floor(daily social-media hours) and CRT low/medium/high; average CRT and RSPAN within each group.
3. Attach group summaries by youth age/gender/hour-band, not by identity. More than one CRT tier can match a youth.
4. Small group support and assumed gender coding are limitations; group values are not individual cognitive measurements.

| Measure | Definition and unit |
|---|---|
| social_media_hours | daily reported hours, distinct from FL579 school-day duration |
| cognitive_reflection_crt_score | implementation: 3 - CRT_Intuitive; definition needs confirmation |
| working_memory_rspan_score | Reading Span score currently validated 0-1 |
| perceived_task_workload_score | NASA-TLX workload; not task completion |
| media_multitasking_score / task_motivation_score | MMI / motivation retained under their source definitions |

## 5. Catalog and lineage

All declared physical columns and constraints are in [schema_columns.csv](../schema_columns.csv); the per-source path is in [LINEAGE.md](LINEAGE.md). Final measures and roles are in [final_mart_features.csv](../../../docs/final_mart/feature_catalog.csv).

Source-field meanings and Gold measure definitions are in [COGNITIVE_RAW_COLUMNS.md](../../../../bronze/nature_cognitive/docs/SOURCE_COLUMNS.md) and [COGNITIVE_GOLD_COLUMNS.md](../COLUMN_DEFINITIONS.md). These technical appendices preserve inspected definitions; unverified gender/CRT/provenance assumptions remain flagged in the current contract.

## 6. Quality checks and reconciliation

Check key uniqueness, invalid ranges, NULLs, source/target row reconciliation and FK or join multiplicity. Do not sum trial rows and people. Cohort exclusions must be reported separately from rejected raw records.

**Recorded counts:** 321 raw; 306 valid; 48 raw age-18 / 47 retained: historical source inspections, not fresh SQL counts.

Current execution evidence and pending checks: [VALIDATION.md](../../../docs/final_mart/VALIDATION.md). No current SQL PASS is asserted by this document.

## 7. Execution and audit evidence

1. [001_create_nature_gold_tables.sql](../../001_create_nature_gold_tables.sql)
2. [002_build_nature_gold.sql](../../002_build_nature_gold.sql)
3. [003_validate_nature_gold.sql](../../003_validate_nature_gold.sql)
4. [004_age_cohort_views.sql](../../004_age_cohort_views.sql)

Follow [RUNBOOK.md](../../../../docs/RUNBOOK.md) for dependencies, destructive refresh boundaries, file access and failure handling. Existing historical logs are indexed in historical evidence (removed; prior versions remain in Git history).

## 8. Limitations and downstream use

Source DOI/license and codebook unresolved; gender mapping and CRT interpretation provisional. Age-18 n=47 is small. These records are independent of Chiossi participants and FL579 youths.

See [INTEGRATION.md](../../../docs/final_mart/INTEGRATION.md) before attaching group context; storage in Gold does not make a field an approved model input.
