# UKHLS Wave 15 — Gold

**Contract version:** 2026-12-12 / Final Mart V2. **Database:** `[main-db]`.

## 1. Purpose and scope

Publish explicitly grained analytical facts, dimensions and reporting views.

**Source:** Understanding Society / University of Essex / UK Data Service SN 6614, o_ wave. **Access / provenance:** https://datacatalogue.ukdataservice.ac.uk/studies/study/6614.

## 2. Inputs and outputs

Files: `o_indresp.csv; UTF-8 semicolon file, two header lines, 3,483 positions in the inspected export`.

Objects: `gold.loneliness_trends_mart; eleven lookup dimensions; gold.v_ukhls_16_18`.

| Object declared by relevant scripts | Kind | SQL definition |
|---|---|---|
| gold.dim_sex | TABLE | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/001_create_gold_ukhls.sql |
| gold.dim_age_group | TABLE | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/001_create_gold_ukhls.sql |
| gold.dim_region | TABLE | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/001_create_gold_ukhls.sql |
| gold.dim_marital_status | TABLE | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/001_create_gold_ukhls.sql |
| gold.dim_ethnicity | TABLE | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/001_create_gold_ukhls.sql |
| gold.dim_qualification | TABLE | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/001_create_gold_ukhls.sql |
| gold.dim_employment | TABLE | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/001_create_gold_ukhls.sql |
| gold.dim_health_category | TABLE | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/001_create_gold_ukhls.sql |
| gold.dim_loneliness_level | TABLE | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/001_create_gold_ukhls.sql |
| gold.dim_isolation_level | TABLE | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/001_create_gold_ukhls.sql |
| gold.dim_ghq_severity | TABLE | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/001_create_gold_ukhls.sql |
| gold.loneliness_trends_mart | TABLE | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/001_create_gold_ukhls.sql |
| silver.ukhls_transformation_log | TABLE | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/002_populate_gold_ukhls.sql |
| silver.data_quality_results | TABLE | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/003_validate_gold_ukhls.sql |
| gold.v_clustering_feature_matrix | VIEW | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/004_gold_views_datamining.sql |
| gold.v_association_rule_transactions | VIEW | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/004_gold_views_datamining.sql |
| gold.v_loneliness_demographic_summary | VIEW | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/004_gold_views_datamining.sql |
| gold.v_ukhls_16_18 | VIEW | sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/005_age_cohort_view.sql |

## 3. Grain, keys and population

**Source grain:** one person x survey wave. **Business key:** pidp x wave_number (15); hidp is household context.

**Analytical cohort:** derived respondent age o_age_dv / age_dv between 16 and 18.

## 4. Transformation and missing-value rules

1. Person-wave fact uses sex, age-group, region, marital, ethnicity, qualification, employment, health, loneliness, isolation and GHQ severity dimensions.
2. Validate dimension foreign keys and person-wave uniqueness before applying final group averages.
3. Final group is age x gender; country is deliberately not a join key. UK wellbeing means are independent context for EU respondents.
4. The object name loneliness_trends_mart is historical; one loaded wave supports cross-sectional summaries only.

| Measure | Definition and unit |
|---|---|
| loneliness_score | o_sclonely single-item frequency, 1-3; not automatically the summed UCLA 3-item scale |
| isolation_score | source isolation frequency; retain its own definition |
| ghq_caseness_score | GHQ caseness 0-12, distinct from Likert GHQ 0-36 |
| sf12_mental / life_sat_mean | source/derived mental-functioning and life-satisfaction measures; see SQL rules catalog |
| social_media_hours | NULL: not collected as equivalent hours in loaded file |

## 5. Catalog and lineage

All declared physical columns and constraints are in [schema_columns.csv](schema_columns.csv); the per-source path is in [LINEAGE.md](LINEAGE.md). Final measures and roles are in [final_mart_features.csv](../../docs/final_mart/feature_catalog.csv).

Source variable positions and cleaning rules are preserved in [UKHLS_COLUMN_RULES.md](../../../silver/brain-Rot-Phase2-Silver-UKHLS/docs/COLUMN_RULES.md). The raw-line field preserves all unprojected source variables.

Full inspected source metadata is preserved in [UKHLS_SOURCE_COLUMNS.md](../../../bronze/brain-Rot-Phase1-UKHLS/docs/SOURCE_COLUMNS.md), with historical inspection status.

## 6. Quality checks and reconciliation

Check key uniqueness, invalid ranges, NULLs, source/target row reconciliation and FK or join multiplicity. Do not sum trial rows and people. Cohort exclusions must be reported separately from rejected raw records.

**Recorded counts:** 14,870 raw lines including two headers; 14,868 responses; 510 selected: historical inspection / EDA 2026-12-02.

Current execution evidence and pending checks: [VALIDATION.md](../../docs/final_mart/VALIDATION.md). No current SQL PASS is asserted by this document.

## 7. Execution and audit evidence

1. [001_create_gold_ukhls.sql](../gold/001_create_gold_ukhls.sql)
2. [002_populate_gold_ukhls.sql](../gold/002_populate_gold_ukhls.sql)
3. [003_validate_gold_ukhls.sql](../gold/003_validate_gold_ukhls.sql)
4. [004_gold_views_datamining.sql](../gold/004_gold_views_datamining.sql)
5. [005_age_cohort_view.sql](../gold/005_age_cohort_view.sql)

Follow [RUNBOOK.md](../../../docs/RUNBOOK.md) for dependencies, destructive refresh boundaries, file access and failure handling. Existing historical logs are indexed in historical evidence (removed; prior versions remain in Git history).

## 8. Limitations and downstream use

Wave 15 only; no longitudinal trend. Current source version and license require source-specific checks. Historical 14,868-row PASS is not a current instance validation. UK context is not an individual measurement on FL579 youth.

See [INTEGRATION.md](../../docs/final_mart/INTEGRATION.md) before attaching group context; storage in Gold does not make a field an approved model input.
