# FL579 youth — Gold

**Contract version:** 2026-12-12 / Final Mart V2. **Database:** `[main-db]`.

## 1. Purpose and scope

Publish explicitly grained analytical facts, dimensions and reporting views.

**Source:** European Commission / GESIS ZA9166 v1.0.0; independent youth sample. **Access / provenance:** https://data.europa.eu/data/datasets/s3686_fl579_eng.

## 2. Inputs and outputs

Files: `ZA9166_youths_v1-0-0.csv (168 columns); .dta is the label/code provenance`.

Objects: `gold.dim_eb_youths_participants; gold.fact_eb_youths_survey; gold.v_eb_youth_16_18`.

| Object declared by relevant scripts | Kind | SQL definition |
|---|---|---|
| gold.dim_eb_youths_participants | TABLE | sql/gold/flash_eurobarometer_579/001_gold_star_schema_and_marts.sql |
| gold.fact_eb_youths_survey | TABLE | sql/gold/flash_eurobarometer_579/001_gold_star_schema_and_marts.sql |
| gold.dim_eb_parents_participants | TABLE | sql/gold/flash_eurobarometer_579/001_gold_star_schema_and_marts.sql |
| gold.fact_eb_parents_survey | TABLE | sql/gold/flash_eurobarometer_579/001_gold_star_schema_and_marts.sql |
| gold.v_eb_youth_16_18 | VIEW | sql/gold/flash_eurobarometer_579/004_age_reporting_views.sql |
| gold.v_eb_parent_reported_child_16_18 | VIEW | sql/gold/flash_eurobarometer_579/004_age_reporting_views.sql |

## 3. Grain, keys and population

**Source grain:** one youth survey response. **Business key:** source-local uniqid -> participant_id -> source_person_id.

**Analytical cohort:** respondent age 16-18; sd2 codes 4/5/6 or exact age labels.

## 4. Transformation and missing-value rules

1. Dimension participant_key joins fact participant_key 1:N by schema; the response grain should reconcile 1:1 to Silver participant_id for the current full-load snapshot.
2. Reporting view also joins Silver by participant_id for survey measures; this is a documented within-source business-key join, not a materialized full measurement fact.
3. Q7 five-category perceived impact is retained in Gold. Only the binary model groups 1/2 vs 4/5 and excludes 3; no target remapping is applied to warehouse source values.
4. Seven new V2 columns are passed from Silver to the youth mart and appended to the final mart. They do not change join predicates, cohort membership or historical fitted feature sets.

| Measure | Definition and unit |
|---|---|
| usage_hours / social_media_minutes_school_day | Q3b social-media time; hours / minutes |
| perceived_impact_ordinal | Q7: 1 very positive through 5 very negative; not a clinical diagnosis |
| weight_w1 / weight_w87 | retained country/EU scope weights; current model/EDA estimates are unweighted |

## 5. Catalog and lineage

All declared physical columns and constraints are in [schema_columns.csv](../schema_columns.csv); the per-source path is in [LINEAGE.md](LINEAGE.md). Final measures and roles are in [final_mart_features.csv](../../../docs/final_mart/feature_catalog.csv).

Original question labels, codes, missing codes and weight scopes are in [columns.csv](../../../../bronze/flash_eurobarometer_579/columns.csv); exact Silver projections are in [fl579_silver_column_rules.csv](../../../../silver/flash_eurobarometer_579/fl579_silver_column_rules.csv). These CSVs are the single maintained copies, not duplicated handover snapshots.

## 6. Quality checks and reconciliation

Check key uniqueness, invalid ranges, NULLs, source/target row reconciliation and FK or join multiplicity. Do not sum trial rows and people. Cohort exclusions must be reported separately from rejected raw records.

**Recorded counts:** 26,297 raw/Silver; 10,646 age-16-18 Gold: historical inspection / EDA dated 2026-12-02, not a current SQL PASS.

Current execution evidence and pending checks: [VALIDATION.md](../../../docs/final_mart/VALIDATION.md). No current SQL PASS is asserted by this document.

## 7. Execution and audit evidence

1. [001_gold_star_schema_and_marts.sql](../../001_gold_star_schema_and_marts.sql)
2. [002_load_gold_from_silver.sql](../../002_load_gold_from_silver.sql)
3. [003_gold_quality_checks.sql](../../003_gold_quality_checks.sql)
4. [004_age_reporting_views.sql](../../004_age_reporting_views.sql)

Follow [RUNBOOK.md](../../../../docs/RUNBOOK.md) for dependencies, destructive refresh boundaries, file access and failure handling. Existing historical logs are indexed in historical evidence (removed; prior versions remain in Git history).

## 8. Limitations and downstream use

Selected Q6b/Q10 item texts remain partial until official item-level crosswalk verification. No causation or clinical diagnosis. FL579-specific redistribution terms and survey weight methodology still require source confirmation.

See [INTEGRATION.md](../../../docs/final_mart/INTEGRATION.md) before attaching group context; storage in Gold does not make a field an approved model input.
