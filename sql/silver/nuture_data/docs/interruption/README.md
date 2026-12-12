# Independent interruption experiment — Silver

**Contract version:** 2026-12-12 / Final Mart V2. **Database:** `[main-db]`.

## 1. Purpose and scope

Apply source-specific cleaning and preserve the full valid population before cohort views.

**Source:** Chiossi et al., CHI 2023; DaRUS dataset 3327 (2024) as supplied research provenance. **Access / provenance:** https://doi.org/10.18419/DARUS-3327.

## 2. Inputs and outputs

Files: `q.csv (questionnaire), acc.csv (accuracy), ddm.csv (parameters), rt.csv (stimulus trials)`.

Objects: `silver.nature_participant_questionnaire; silver.nature_task_results; silver.nature_trial_records`.

| Object declared by relevant scripts | Kind | SQL definition |
|---|---|---|
| silver.nature_cleaning_rules | TABLE | sql/silver/nuture_data/001_create_nature_silver_tables.sql |
| silver.nature_rejected_rows | TABLE | sql/silver/nuture_data/001_create_nature_silver_tables.sql |
| silver.nature_transformation_log | TABLE | sql/silver/nuture_data/001_create_nature_silver_tables.sql |
| silver.nature_participant_questionnaire | TABLE | sql/silver/nuture_data/001_create_nature_silver_tables.sql |
| silver.nature_task_results | TABLE | sql/silver/nuture_data/001_create_nature_silver_tables.sql |
| silver.nature_trial_records | TABLE | sql/silver/nuture_data/001_create_nature_silver_tables.sql |
| silver.nature_mendeley_survey | TABLE | sql/silver/nuture_data/001_create_nature_silver_tables.sql |
| silver.transform_nature_silver | PROCEDURE | sql/silver/nuture_data/002_transform_nature_silver.sql |
| silver.validate_nature_silver | PROCEDURE | sql/silver/nuture_data/003_validate_nature_silver.sql |
| silver.v_nature_mendeley_age_18 | VIEW | sql/silver/nuture_data/004_age_cohort_view.sql |
| silver.v_nature_interruption_join_fields | VIEW | sql/silver/nuture_data/004_age_cohort_view.sql |

## 3. Grain, keys and population

**Source grain:** questionnaire: participant; acc/ddm: participant x task x phase; rt: individual trial. **Business key:** folder_id within experiment; acc/ddm composite folder_id x task x measure.

**Analytical cohort:** no row-level age filter: participant ages are absent from the supplied task tables.

## 4. Transformation and missing-value rules

1. Validate participant/task/phase keys; convert accuracy and DDM numerics and boolean trial outcomes.
2. Keep timeouts with NULL response time; distinguish no response from incorrect response and from zero seconds.
3. Deduplicate exact trials under the implemented rule; historical report gives one duplicate and 103 timeouts.
4. No age, country or social-media-hours value is invented for joining. Internal joins use folder_id and task/phase.

## 5. Catalog and lineage

All declared physical columns and constraints are in [schema_columns.csv](../schema_columns.csv); the per-source path is in [LINEAGE.md](../../../../gold/nuture_data/docs/interruption/LINEAGE.md). Final measures and roles are in [final_mart_features.csv](../../../../gold/docs/final_mart/feature_catalog.csv).

Source-field meanings and Gold measure definitions are in [COGNITIVE_RAW_COLUMNS.md](../../../../bronze/nature_cognitive/docs/SOURCE_COLUMNS.md) and [COGNITIVE_GOLD_COLUMNS.md](../../../../gold/nuture_data/docs/COLUMN_DEFINITIONS.md). These technical appendices preserve inspected definitions; unverified gender/CRT/provenance assumptions remain flagged in the current contract.

## 6. Quality checks and reconciliation

Check key uniqueness, invalid ranges, NULLs, source/target row reconciliation and FK or join multiplicity. Do not sum trial rows and people. Cohort exclusions must be reported separately from rejected raw records.

**Recorded counts:** 60 participants; 240 acc/ddm phase rows; 21,480 raw trials / 21,479 retained; 120 paired participant-tasks: historical source/EDA reports.

Current execution evidence and pending checks: [VALIDATION.md](../../../../gold/docs/final_mart/VALIDATION.md). No current SQL PASS is asserted by this document.

## 7. Execution and audit evidence

1. [001_create_nature_silver_tables.sql](../../001_create_nature_silver_tables.sql)
2. [002_transform_nature_silver.sql](../../002_transform_nature_silver.sql)
3. [003_validate_nature_silver.sql](../../003_validate_nature_silver.sql)
4. [004_age_cohort_view.sql](../../004_age_cohort_view.sql)

Follow [RUNBOOK.md](../../../../docs/RUNBOOK.md) for dependencies, destructive refresh boundaries, file access and failure handling. Existing historical logs are indexed in historical evidence (removed; prior versions remain in Git history).

## 8. Limitations and downstream use

No documented row-level age/country/media-hours; do not call the cohort adolescents. Cohort conditions are assigned experiment groups, not preferred social-media platforms. Historical contract DOI s41598-025-92108-x is not verified provenance.

See [INTEGRATION.md](../../../../gold/docs/final_mart/INTEGRATION.md) before attaching group context; storage in Gold does not make a field an approved model input.
