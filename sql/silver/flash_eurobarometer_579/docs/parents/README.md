# FL579 parent — Silver

**Contract version:** 2026-12-12 / Final Mart V2. **Database:** `[main-db]`.

## 1. Purpose and scope

Apply source-specific cleaning and preserve the full valid population before cohort views.

**Source:** European Commission / GESIS ZA9166 v1.0.0; independently sampled parents. **Access / provenance:** https://data.europa.eu/data/datasets/s3686_fl579_eng.

## 2. Inputs and outputs

Files: `ZA9166_parents_v1-0-0.csv (162 columns)`.

Objects: `silver.eb_fl579_parents; silver.v_eb_parent_reported_child_16_18`.

| Object declared by relevant scripts | Kind | SQL definition |
|---|---|---|
| silver.eb_fl579_rejections | TABLE | sql/silver/flash_eurobarometer_579/001_create_silver_fl579.sql |
| silver.eb_fl579_conversion_issues | TABLE | sql/silver/flash_eurobarometer_579/001_create_silver_fl579.sql |
| silver.eb_fl579_question_metadata | TABLE | sql/silver/flash_eurobarometer_579/001_create_silver_fl579.sql |
| silver.eb_fl579_youths | TABLE | sql/silver/flash_eurobarometer_579/001_create_silver_fl579.sql |
| silver.eb_fl579_parents | TABLE | sql/silver/flash_eurobarometer_579/001_create_silver_fl579.sql |
| silver.eb_fl579_transformation_log | TABLE | sql/silver/flash_eurobarometer_579/002_transform_silver_fl579.sql |
| silver.v_eb_youth_16_18 | VIEW | sql/silver/flash_eurobarometer_579/004_age_cohort_views.sql |
| silver.v_eb_parent_reported_child_16_18 | VIEW | sql/silver/flash_eurobarometer_579/004_age_cohort_views.sql |

## 3. Grain, keys and population

**Source grain:** one parent response about a reported child. **Business key:** parent-sample uniqid -> participant_id -> source_person_id.

**Analytical cohort:** reported child's age 16-18 from sd2, not parent's age d1.

## 4. Transformation and missing-value rules

1. Retain all cleaned parent rows; cohort view decodes the reported child's sd2, while d1 remains the parent's own age.
2. SD1 is the reported child's gender in this mart. Q2a screen estimate is total-screen time, not social-media hours.
3. Blank/duplicate IDs are rejected and logged; failed numeric conversions become NULL and are logged.
4. dx1 yes-regularly / yes-occasionally are grouped as social-media participation only in the final-mart group construction.

## 5. Catalog and lineage

All declared physical columns and constraints are in [schema_columns.csv](../schema_columns.csv); the per-source path is in [LINEAGE.md](../../../../gold/flash_eurobarometer_579/docs/parents/LINEAGE.md). Final measures and roles are in [final_mart_features.csv](../../../../gold/docs/final_mart/feature_catalog.csv).

Original question labels, codes, missing codes and weight scopes are in [columns.csv](../../../../bronze/flash_eurobarometer_579/columns.csv); exact Silver projections are in [fl579_silver_column_rules.csv](../../fl579_silver_column_rules.csv). These CSVs are the single maintained copies, not duplicated handover snapshots.

## 6. Quality checks and reconciliation

Check key uniqueness, invalid ranges, NULLs, source/target row reconciliation and FK or join multiplicity. Do not sum trial rows and people. Cohort exclusions must be reported separately from rejected raw records.

**Recorded counts:** 12,737 raw/Silver; 1,741 selected: historical source inspection / EDA 2026-12-02, not rechecked live.

Current execution evidence and pending checks: [VALIDATION.md](../../../../gold/docs/final_mart/VALIDATION.md). No current SQL PASS is asserted by this document.

## 7. Execution and audit evidence

1. [001_create_silver_fl579.sql](../../001_create_silver_fl579.sql)
2. [002_transform_silver_fl579.sql](../../002_transform_silver_fl579.sql)
3. [003_validate_silver_fl579.sql](../../003_validate_silver_fl579.sql)
4. [004_age_cohort_views.sql](../../004_age_cohort_views.sql)

Follow [RUNBOOK.md](../../../../docs/RUNBOOK.md) for dependencies, destructive refresh boundaries, file access and failure handling. Existing historical logs are indexed in historical evidence (removed; prior versions remain in Git history).

## 8. Limitations and downstream use

Q8/Q10 concern/action item meanings are still partly unverified. Aggregate differences between independent samples cannot be interpreted as paired parent-child disagreement.

See [INTEGRATION.md](../../../../gold/docs/final_mart/INTEGRATION.md) before attaching group context; storage in Gold does not make a field an approved model input.
