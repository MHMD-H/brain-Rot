# UKHLS Wave 15 — Bronze

**Contract version:** 2026-12-12 / Final Mart V2. **Database:** `[main-db]`.

## 1. Purpose and scope

Preserve the original source before analytical transformation.

**Source:** Understanding Society / University of Essex / UK Data Service SN 6614, o_ wave. **Access / provenance:** https://datacatalogue.ukdataservice.ac.uk/studies/study/6614.

## 2. Inputs and outputs

Files: `o_indresp.csv; UTF-8 semicolon file, two header lines, 3,483 positions in the inspected export`.

Objects: `bronze.uk_indresp_raw; bronze.v_uk_indresp_load`.

| Object declared by relevant scripts | Kind | SQL definition |
|---|---|---|
| bronze.load_uk_indresp | PROCEDURE | sql/bronze/brain-Rot-Phase1-UKHLS/bronze/load/load_bronze_uk_indresp.sql |
| bronze.uk_indresp_raw | TABLE | sql/bronze/brain-Rot-Phase1-UKHLS/bronze/tables/create_bronze_uk_indresp.sql |
| bronze.v_uk_indresp_load | VIEW | sql/bronze/brain-Rot-Phase1-UKHLS/bronze/tables/create_bronze_uk_indresp.sql |
| bronze.source_files | TABLE | sql/bronze/brain-Rot-Phase1-UKHLS/bronze/tables/create_bronze_uk_indresp.sql |
| bronze.ingestion_log | TABLE | sql/bronze/brain-Rot-Phase1-UKHLS/bronze/tables/create_bronze_uk_indresp.sql |

## 3. Grain, keys and population

**Source grain:** one person x survey wave. **Business key:** pidp x wave_number (15); hidp is household context.

**Analytical cohort:** derived respondent age o_age_dv / age_dv between 16 and 18.

## 4. Transformation and missing-value rules

1. Keep complete raw lines in NVARCHAR(MAX); do not create a physical 3,483-column table or lose raw variables.
2. Two headers are retained. Header/token alignment must be checked against the exact file version before positional parsing.
3. Use source_files and ingestion_log for file checksum and batch; license is the applicable UKDS access agreement, not an assumed public-data license.

## 5. Catalog and lineage

All declared physical columns and constraints are in [schema_columns.csv](schema_columns.csv); the per-source path is in [LINEAGE.md](../../../gold/brain-Rot-Phase3-Gold-UKHLS/docs/LINEAGE.md). Final measures and roles are in [final_mart_features.csv](../../../gold/docs/final_mart/feature_catalog.csv).

Source variable positions and cleaning rules are preserved in [UKHLS_COLUMN_RULES.md](../../../silver/brain-Rot-Phase2-Silver-UKHLS/docs/COLUMN_RULES.md). The raw-line field preserves all unprojected source variables.

Full inspected source metadata is preserved in [UKHLS_SOURCE_COLUMNS.md](SOURCE_COLUMNS.md), with historical inspection status.

## 6. Quality checks and reconciliation

Check key uniqueness, invalid ranges, NULLs, source/target row reconciliation and FK or join multiplicity. Do not sum trial rows and people. Cohort exclusions must be reported separately from rejected raw records.

**Recorded counts:** 14,870 raw lines including two headers; 14,868 responses; 510 selected: historical inspection / EDA 2026-12-02.

Current execution evidence and pending checks: [VALIDATION.md](../../../gold/docs/final_mart/VALIDATION.md). No current SQL PASS is asserted by this document.

## 7. Execution and audit evidence

1. [create_bronze_uk_indresp.sql](../bronze/tables/create_bronze_uk_indresp.sql)
2. [load_bronze_uk_indresp.sql](../bronze/load/load_bronze_uk_indresp.sql)
3. [validate_bronze_uk_indresp.sql](../bronze/tables/validation/validate_bronze_uk_indresp.sql)

Follow [RUNBOOK.md](../../../docs/RUNBOOK.md) for dependencies, destructive refresh boundaries, file access and failure handling. Existing historical logs are indexed in historical evidence (removed; prior versions remain in Git history).

## 8. Limitations and downstream use

Wave 15 only; no longitudinal trend. Current source version and license require source-specific checks. Historical 14,868-row PASS is not a current instance validation. UK context is not an individual measurement on FL579 youth.

See [INTEGRATION.md](../../../gold/docs/final_mart/INTEGRATION.md) before attaching group context; storage in Gold does not make a field an approved model input.
