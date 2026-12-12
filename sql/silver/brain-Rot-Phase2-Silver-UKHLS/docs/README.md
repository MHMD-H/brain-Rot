# UKHLS Wave 15 — Silver

**Contract version:** 2026-12-12 / Final Mart V2. **Database:** `[main-db]`.

## 1. Purpose and scope

Apply source-specific cleaning and preserve the full valid population before cohort views.

**Source:** Understanding Society / University of Essex / UK Data Service SN 6614, o_ wave. **Access / provenance:** https://datacatalogue.ukdataservice.ac.uk/studies/study/6614.

## 2. Inputs and outputs

Files: `o_indresp.csv; UTF-8 semicolon file, two header lines, 3,483 positions in the inspected export`.

Objects: `silver.ukhls_person_wave; silver.v_ukhls_16_18`.

| Object declared by relevant scripts | Kind | SQL definition |
|---|---|---|
| silver.ukhls_rejected_records | TABLE | sql/silver/brain-Rot-Phase2-Silver-UKHLS/silver/001_create_silver_ukhls.sql |
| silver.ukhls_person_wave | TABLE | sql/silver/brain-Rot-Phase2-Silver-UKHLS/silver/001_create_silver_ukhls.sql |
| silver.ukhls_transformation_log | TABLE | sql/silver/brain-Rot-Phase2-Silver-UKHLS/silver/002_transform_silver_ukhls.sql |
| silver.data_quality_results | TABLE | sql/silver/brain-Rot-Phase2-Silver-UKHLS/silver/003_validate_silver_ukhls.sql |
| silver.v_ukhls_16_18 | VIEW | sql/silver/brain-Rot-Phase2-Silver-UKHLS/silver/004_age_cohort_view.sql |

## 3. Grain, keys and population

**Source grain:** one person x survey wave. **Business key:** pidp x wave_number (15); hidp is household context.

**Analytical cohort:** derived respondent age o_age_dv / age_dv between 16 and 18.

## 4. Transformation and missing-value rules

1. Tokenize only documented positions; invalid/non-positive pidp is rejected to ukhls_rejected_records.
2. Map negative survey missing codes to NULL for analytical fields; cast demographics, dates, scores and weights to typed values.
3. Preserve pidp, wave=15 and survey-weight scope. Do not impute uncollected social-media-hour measurements from o_netuse frequency.
4. Keep the full person-wave table; select the 16-18 subgroup through its cohort view.

## 5. Catalog and lineage

All declared physical columns and constraints are in [schema_columns.csv](schema_columns.csv); the per-source path is in [LINEAGE.md](../../../gold/brain-Rot-Phase3-Gold-UKHLS/docs/LINEAGE.md). Final measures and roles are in [final_mart_features.csv](../../../gold/docs/final_mart/feature_catalog.csv).

Source variable positions and cleaning rules are preserved in [UKHLS_COLUMN_RULES.md](COLUMN_RULES.md). The raw-line field preserves all unprojected source variables.

Full inspected source metadata is preserved in [UKHLS_SOURCE_COLUMNS.md](../../../bronze/brain-Rot-Phase1-UKHLS/docs/SOURCE_COLUMNS.md), with historical inspection status.

## 6. Quality checks and reconciliation

Check key uniqueness, invalid ranges, NULLs, source/target row reconciliation and FK or join multiplicity. Do not sum trial rows and people. Cohort exclusions must be reported separately from rejected raw records.

**Recorded counts:** 14,870 raw lines including two headers; 14,868 responses; 510 selected: historical inspection / EDA 2026-12-02.

Current execution evidence and pending checks: [VALIDATION.md](../../../gold/docs/final_mart/VALIDATION.md). No current SQL PASS is asserted by this document.

## 7. Execution and audit evidence

1. [001_create_silver_ukhls.sql](../silver/001_create_silver_ukhls.sql)
2. [002_transform_silver_ukhls.sql](../silver/002_transform_silver_ukhls.sql)
3. [003_validate_silver_ukhls.sql](../silver/003_validate_silver_ukhls.sql)
4. [004_age_cohort_view.sql](../silver/004_age_cohort_view.sql)

Follow [RUNBOOK.md](../../../docs/RUNBOOK.md) for dependencies, destructive refresh boundaries, file access and failure handling. Existing historical logs are indexed in historical evidence (removed; prior versions remain in Git history).

## 8. Limitations and downstream use

Wave 15 only; no longitudinal trend. Current source version and license require source-specific checks. Historical 14,868-row PASS is not a current instance validation. UK context is not an individual measurement on FL579 youth.

See [INTEGRATION.md](../../../gold/docs/final_mart/INTEGRATION.md) before attaching group context; storage in Gold does not make a field an approved model input.
