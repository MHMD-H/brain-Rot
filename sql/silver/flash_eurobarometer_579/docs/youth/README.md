# FL579 youth — Silver

**Contract version:** 2026-12-12 / Final Mart V2. **Database:** `[main-db]`.

## 1. Purpose and scope

Apply source-specific cleaning and preserve the full valid population before cohort views.

**Source:** European Commission / GESIS ZA9166 v1.0.0; independent youth sample. **Access / provenance:** https://data.europa.eu/data/datasets/s3686_fl579_eng.

## 2. Inputs and outputs

Files: `ZA9166_youths_v1-0-0.csv (168 columns); .dta is the label/code provenance`.

Objects: `silver.eb_fl579_youths; silver.v_eb_youth_16_18`.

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

**Source grain:** one youth survey response. **Business key:** source-local uniqid -> participant_id -> source_person_id.

**Analytical cohort:** respondent age 16-18; sd2 codes 4/5/6 or exact age labels.

## 4. Transformation and missing-value rules

1. Reject blank or duplicate participant IDs according to source rules; log numeric conversion issues rather than deleting otherwise valid respondents.
2. Typed durations use TRY_CONVERT; other survey answers remain label-aware. Retain full Silver; age filtering is a view.
3. Q3a/c/d/e are study, messaging, TV/video/streaming and gaming. Both hr/min components must be valid; total <=1440 minutes; NULL propagates.
4. Q2a/Q2b are total screen time on a school day / weekend day. Signed difference is weekend minus school day; it is not a social-media weekend difference.

## 5. Catalog and lineage

All declared physical columns and constraints are in [schema_columns.csv](../schema_columns.csv); the per-source path is in [LINEAGE.md](../../../../gold/flash_eurobarometer_579/docs/youth/LINEAGE.md). Final measures and roles are in [final_mart_features.csv](../../../../gold/docs/final_mart/feature_catalog.csv).

Original question labels, codes, missing codes and weight scopes are in [columns.csv](../../../../bronze/flash_eurobarometer_579/columns.csv); exact Silver projections are in [fl579_silver_column_rules.csv](../../fl579_silver_column_rules.csv). These CSVs are the single maintained copies, not duplicated handover snapshots.

## 6. Quality checks and reconciliation

Check key uniqueness, invalid ranges, NULLs, source/target row reconciliation and FK or join multiplicity. Do not sum trial rows and people. Cohort exclusions must be reported separately from rejected raw records.

**Recorded counts:** 26,297 raw/Silver; 10,646 age-16-18 Gold: historical inspection / EDA dated 2026-12-02, not a current SQL PASS.

Current execution evidence and pending checks: [VALIDATION.md](../../../../gold/docs/final_mart/VALIDATION.md). No current SQL PASS is asserted by this document.

## 7. Execution and audit evidence

1. [001_create_silver_fl579.sql](../../001_create_silver_fl579.sql)
2. [002_transform_silver_fl579.sql](../../002_transform_silver_fl579.sql)
3. [003_validate_silver_fl579.sql](../../003_validate_silver_fl579.sql)
4. [004_age_cohort_views.sql](../../004_age_cohort_views.sql)

Follow [RUNBOOK.md](../../../../docs/RUNBOOK.md) for dependencies, destructive refresh boundaries, file access and failure handling. Existing historical logs are indexed in historical evidence (removed; prior versions remain in Git history).

## 8. Limitations and downstream use

Selected Q6b/Q10 item texts remain partial until official item-level crosswalk verification. No causation or clinical diagnosis. FL579-specific redistribution terms and survey weight methodology still require source confirmation.

See [INTEGRATION.md](../../../../gold/docs/final_mart/INTEGRATION.md) before attaching group context; storage in Gold does not make a field an approved model input.
