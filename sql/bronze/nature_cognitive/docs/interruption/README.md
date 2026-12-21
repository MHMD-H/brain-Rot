# Independent interruption experiment — Bronze

**Contract version:** 2026-12-12 / Final Mart V2. **Database:** `[main-db]`.

## 1. Purpose and scope

Preserve the original source before analytical transformation.

**Source:** Chiossi et al., CHI 2023; DaRUS dataset 3327 (2024) as supplied research provenance. **Access / provenance:** https://doi.org/10.18419/DARUS-3327.

## 2. Inputs and outputs

Files: `q.csv (questionnaire), acc.csv (accuracy), ddm.csv (parameters), rt.csv (stimulus trials)`.

Objects: `bronze.nature_q_raw; bronze.nature_acc_raw; bronze.nature_ddm_raw; bronze.nature_rt_raw`.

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

**Source grain:** questionnaire: participant; acc/ddm: participant x task x phase; rt: individual trial. **Business key:** folder_id within experiment; acc/ddm composite folder_id x task x measure.

**Analytical cohort:** no row-level age filter: participant ages are absent from the supplied task tables.

## 4. Transformation and missing-value rules

1. Retain files at their own grain; do not average raw trials during ingestion.
2. folder_id only links the experiment's own files. Similar-looking IDs in another study are unrelated.
3. Record file hashes and group vocabulary: an older contract mentions podcast/no, whereas the later supplied study and EDA use rest/tiktok/twitter/youtube; recheck snapshot identity rather than silently relabeling.

## 5. Catalog and lineage

All declared physical columns and constraints are in [schema_columns.csv](../schema_columns.csv); the per-source path is in [LINEAGE.md](../../../../gold/nuture_data/docs/interruption/LINEAGE.md). Final measures and roles are in [final_mart_features.csv](../../../../gold/docs/final_mart/feature_catalog.csv).

Source-field meanings and Gold measure definitions are in [COGNITIVE_RAW_COLUMNS.md](../SOURCE_COLUMNS.md) and [COGNITIVE_GOLD_COLUMNS.md](../../../../gold/nuture_data/docs/COLUMN_DEFINITIONS.md). These technical appendices preserve inspected definitions; unverified gender/CRT/provenance assumptions remain flagged in the current contract.

## 6. Quality checks and reconciliation

Check key uniqueness, invalid ranges, NULLs, source/target row reconciliation and FK or join multiplicity. Do not sum trial rows and people. Cohort exclusions must be reported separately from rejected raw records.

**Recorded counts:** 60 participants; 240 acc/ddm phase rows; 21,480 raw trials / 21,479 retained; 120 paired participant-tasks: historical source/EDA reports.

Current execution evidence and pending checks: [VALIDATION.md](../../../../gold/docs/final_mart/VALIDATION.md). No current SQL PASS is asserted by this document.

## 7. Execution and audit evidence

1. [001_create_nature_bronze_tables.sql](../../tables/001_create_nature_bronze_tables.sql)
2. [002_load_nature_bronze.sql](../../load/002_load_nature_bronze.sql)
3. [003_validate_profile_nature_bronze.sql](../../validation/003_validate_profile_nature_bronze.sql)

Follow [RUNBOOK.md](../../../../docs/RUNBOOK.md) for dependencies, destructive refresh boundaries, file access and failure handling. Existing historical logs are indexed in historical evidence (removed; prior versions remain in Git history).

## 8. Limitations and downstream use

No documented row-level age/country/media-hours; do not call the cohort adolescents. Cohort conditions are assigned experiment groups, not preferred social-media platforms. Historical contract DOI s41598-025-92108-x is not verified provenance.

See [INTEGRATION.md](../../../../gold/docs/final_mart/INTEGRATION.md) before attaching group context; storage in Gold does not make a field an approved model input.
