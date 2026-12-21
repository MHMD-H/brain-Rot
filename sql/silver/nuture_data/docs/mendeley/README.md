# Independent Mendeley cognitive survey — Silver

**Contract version:** 2026-12-12 / Final Mart V2. **Database:** `[main-db]`.

## 1. Purpose and scope

Apply source-specific cleaning and preserve the full valid population before cohort views.

**Source:** Local mendeley_data.csv.csv; original publication / dataset DOI unresolved. **Access / provenance:** Unresolved: do not attribute this file to Feng 2026 or the interruption experiment.

## 2. Inputs and outputs

Files: `mendeley_data.csv.csv; 12 original fields; historical SHA-256 47bc18022fb4e59c184105dd445bddb12cd2e68232ca0600dbc401f00df1b037`.

Objects: `silver.nature_mendeley_survey; silver.v_nature_mendeley_age_18`.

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

**Source grain:** one independent survey respondent. **Business key:** ID -> participant_id; no relationship to experiment folder_id.

**Analytical cohort:** age 18 only for final-mart context; all valid ages retained in full Silver/Gold.

## 4. Transformation and missing-value rules

1. Cast reported daily hours, MMI, DASS, CRT_Intuitive, RSPAN, NASA-TLX and motivation; retain missing age/video-game flags.
2. Current implementation quarantines duplicate IDs and RSPAN outside 0-1 / NASA-TLX outside 0-100. Historical exclusions are 15 rows; verify the true source scales.
3. Current crt_reflective_score = 3 - CRT_Intuitive requires codebook validation before interpreting it as correct CRT answers.
4. Gender 1=female, 2=male is explicitly an unverified implementation assumption. It currently affects the final join and must not be presented as verified metadata.

## 5. Catalog and lineage

All declared physical columns and constraints are in [schema_columns.csv](../schema_columns.csv); the per-source path is in [LINEAGE.md](../../../../gold/nuture_data/docs/mendeley/LINEAGE.md). Final measures and roles are in [final_mart_features.csv](../../../../gold/docs/final_mart/feature_catalog.csv).

Source-field meanings and Gold measure definitions are in [COGNITIVE_RAW_COLUMNS.md](../../../../bronze/nature_cognitive/docs/SOURCE_COLUMNS.md) and [COGNITIVE_GOLD_COLUMNS.md](../../../../gold/nuture_data/docs/COLUMN_DEFINITIONS.md). These technical appendices preserve inspected definitions; unverified gender/CRT/provenance assumptions remain flagged in the current contract.

## 6. Quality checks and reconciliation

Check key uniqueness, invalid ranges, NULLs, source/target row reconciliation and FK or join multiplicity. Do not sum trial rows and people. Cohort exclusions must be reported separately from rejected raw records.

**Recorded counts:** 321 raw; 306 valid; 48 raw age-18 / 47 retained: historical source inspections, not fresh SQL counts.

Current execution evidence and pending checks: [VALIDATION.md](../../../../gold/docs/final_mart/VALIDATION.md). No current SQL PASS is asserted by this document.

## 7. Execution and audit evidence

1. [001_create_nature_silver_tables.sql](../../001_create_nature_silver_tables.sql)
2. [002_transform_nature_silver.sql](../../002_transform_nature_silver.sql)
3. [003_validate_nature_silver.sql](../../003_validate_nature_silver.sql)
4. [004_age_cohort_view.sql](../../004_age_cohort_view.sql)

Follow [RUNBOOK.md](../../../../docs/RUNBOOK.md) for dependencies, destructive refresh boundaries, file access and failure handling. Existing historical logs are indexed in historical evidence (removed; prior versions remain in Git history).

## 8. Limitations and downstream use

Source DOI/license and codebook unresolved; gender mapping and CRT interpretation provisional. Age-18 n=47 is small. These records are independent of Chiossi participants and FL579 youths.

See [INTEGRATION.md](../../../../gold/docs/final_mart/INTEGRATION.md) before attaching group context; storage in Gold does not make a field an approved model input.
