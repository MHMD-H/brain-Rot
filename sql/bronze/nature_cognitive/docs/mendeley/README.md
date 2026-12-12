# Independent Mendeley cognitive survey — Bronze

**Contract version:** 2026-12-12 / Final Mart V2. **Database:** `[main-db]`.

## 1. Purpose and scope

Preserve the original source before analytical transformation.

**Source:** Local mendeley_data.csv.csv; original publication / dataset DOI unresolved. **Access / provenance:** Unresolved: do not attribute this file to Feng 2026 or the interruption experiment.

## 2. Inputs and outputs

Files: `mendeley_data.csv.csv; 12 original fields; historical SHA-256 47bc18022fb4e59c184105dd445bddb12cd2e68232ca0600dbc401f00df1b037`.

Objects: `bronze.nature_mendeley_raw`.

| Object declared by relevant scripts | Kind | SQL definition |
|---|---|---|
| bronze.load_nature_bronze | PROCEDURE | sql/bronze/nature_cognitive/load/002_load_nature_bronze.sql |
| bronze.nature_ingestion_log | TABLE | sql/bronze/nature_cognitive/tables/001_create_nature_bronze_tables.sql |
| bronze.nature_q_raw | TABLE | sql/bronze/nature_cognitive/tables/001_create_nature_bronze_tables.sql |
| bronze.nature_acc_raw | TABLE | sql/bronze/nature_cognitive/tables/001_create_nature_bronze_tables.sql |
| bronze.nature_ddm_raw | TABLE | sql/bronze/nature_cognitive/tables/001_create_nature_bronze_tables.sql |
| bronze.nature_rt_raw | TABLE | sql/bronze/nature_cognitive/tables/001_create_nature_bronze_tables.sql |
| bronze.nature_mendeley_raw | TABLE | sql/bronze/nature_cognitive/tables/001_create_nature_bronze_tables.sql |

## 3. Grain, keys and population

**Source grain:** one independent survey respondent. **Business key:** ID -> participant_id; no relationship to experiment folder_id.

**Analytical cohort:** age 18 only for final-mart context; all valid ages retained in full Silver/Gold.

## 4. Transformation and missing-value rules

1. Preserve all 12 fields, mixed numeric/Qualtrics identifiers, blanks and source units.
2. The Nature directory name is implementation history, not proof of the source paper or license.
3. Do not apply the experiment's CC BY terms to this independent survey without a verified source crosswalk.

## 5. Catalog and lineage

All declared physical columns and constraints are in [schema_columns.csv](../schema_columns.csv); the per-source path is in [LINEAGE.md](../../../../gold/nuture_data/docs/mendeley/LINEAGE.md). Final measures and roles are in [final_mart_features.csv](../../../../gold/docs/final_mart/feature_catalog.csv).

Source-field meanings and Gold measure definitions are in [COGNITIVE_RAW_COLUMNS.md](../SOURCE_COLUMNS.md) and [COGNITIVE_GOLD_COLUMNS.md](../../../../gold/nuture_data/docs/COLUMN_DEFINITIONS.md). These technical appendices preserve inspected definitions; unverified gender/CRT/provenance assumptions remain flagged in the current contract.

## 6. Quality checks and reconciliation

Check key uniqueness, invalid ranges, NULLs, source/target row reconciliation and FK or join multiplicity. Do not sum trial rows and people. Cohort exclusions must be reported separately from rejected raw records.

**Recorded counts:** 321 raw; 306 valid; 48 raw age-18 / 47 retained: historical source inspections, not fresh SQL counts.

Current execution evidence and pending checks: [VALIDATION.md](../../../../gold/docs/final_mart/VALIDATION.md). No current SQL PASS is asserted by this document.

## 7. Execution and audit evidence

1. [001_create_nature_bronze_tables.sql](../../tables/001_create_nature_bronze_tables.sql)
2. [002_load_nature_bronze.sql](../../load/002_load_nature_bronze.sql)
3. [003_validate_profile_nature_bronze.sql](../../validation/003_validate_profile_nature_bronze.sql)

Follow [RUNBOOK.md](../../../../docs/RUNBOOK.md) for dependencies, destructive refresh boundaries, file access and failure handling. Existing historical logs are indexed in historical evidence (removed; prior versions remain in Git history).

## 8. Limitations and downstream use

Source DOI/license and codebook unresolved; gender mapping and CRT interpretation provisional. Age-18 n=47 is small. These records are independent of Chiossi participants and FL579 youths.

See [INTEGRATION.md](../../../../gold/docs/final_mart/INTEGRATION.md) before attaching group context; storage in Gold does not make a field an approved model input.
