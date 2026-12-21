# FL579 parent — Gold

**Contract version:** 2026-12-12 / Final Mart V2. **Database:** `[main-db]`.

## 1. Purpose and scope

Publish explicitly grained analytical facts, dimensions and reporting views.

**Source:** European Commission / GESIS ZA9166 v1.0.0; independently sampled parents. **Access / provenance:** https://data.europa.eu/data/datasets/s3686_fl579_eng.

## 2. Inputs and outputs

Files: `ZA9166_parents_v1-0-0.csv (162 columns)`.

Objects: `gold.dim_eb_parents_participants; gold.fact_eb_parents_survey; gold.v_eb_parent_reported_child_16_18`.

| Object declared by relevant scripts | Kind | SQL definition |
|---|---|---|
| gold.dim_eb_youths_participants | TABLE | sql/gold/flash_eurobarometer_579/001_gold_star_schema_and_marts.sql |
| gold.fact_eb_youths_survey | TABLE | sql/gold/flash_eurobarometer_579/001_gold_star_schema_and_marts.sql |
| gold.dim_eb_parents_participants | TABLE | sql/gold/flash_eurobarometer_579/001_gold_star_schema_and_marts.sql |
| gold.fact_eb_parents_survey | TABLE | sql/gold/flash_eurobarometer_579/001_gold_star_schema_and_marts.sql |
| gold.v_eb_youth_16_18 | VIEW | sql/gold/flash_eurobarometer_579/004_age_reporting_views.sql |
| gold.v_eb_parent_reported_child_16_18 | VIEW | sql/gold/flash_eurobarometer_579/004_age_reporting_views.sql |

## 3. Grain, keys and population

**Source grain:** one parent response about a reported child. **Business key:** parent-sample uniqid -> participant_id -> source_person_id.

**Analytical cohort:** reported child's age 16-18 from sd2, not parent's age d1.

## 4. Transformation and missing-value rules

1. Parent participant dimension and fact join by participant_key; source reporting view obtains answers from parent Silver by participant_id.
2. Final-mart parent averages group by child age, country, gender and social participation; response_count gives support, not a prediction feature.
3. The youth match attaches an independent parent-group average. It does not identify a youth's parent or family.
4. Keep parent Q6 perceived impact distinct from youth Q7; parent impact mean is excluded from the supervised feature contract.

| Measure | Definition and unit |
|---|---|
| screen_hours | parent-estimated school-day total screen hours; component linkage needs final codebook confirmation |
| child_perceived_impact_ordinal | parent Q6 perception; not youth Q7 |
| child_social_media_use_source_answer | dx1 reported participation; yes regular/occasional, no, unknown |

## 5. Catalog and lineage

All declared physical columns and constraints are in [schema_columns.csv](../schema_columns.csv); the per-source path is in [LINEAGE.md](LINEAGE.md). Final measures and roles are in [final_mart_features.csv](../../../docs/final_mart/feature_catalog.csv).

Original question labels, codes, missing codes and weight scopes are in [columns.csv](../../../../bronze/flash_eurobarometer_579/columns.csv); exact Silver projections are in [fl579_silver_column_rules.csv](../../../../silver/flash_eurobarometer_579/fl579_silver_column_rules.csv). These CSVs are the single maintained copies, not duplicated handover snapshots.

## 6. Quality checks and reconciliation

Check key uniqueness, invalid ranges, NULLs, source/target row reconciliation and FK or join multiplicity. Do not sum trial rows and people. Cohort exclusions must be reported separately from rejected raw records.

**Recorded counts:** 12,737 raw/Silver; 1,741 selected: historical source inspection / EDA 2026-12-02, not rechecked live.

Current execution evidence and pending checks: [VALIDATION.md](../../../docs/final_mart/VALIDATION.md). No current SQL PASS is asserted by this document.

## 7. Execution and audit evidence

1. [001_gold_star_schema_and_marts.sql](../../001_gold_star_schema_and_marts.sql)
2. [002_load_gold_from_silver.sql](../../002_load_gold_from_silver.sql)
3. [003_gold_quality_checks.sql](../../003_gold_quality_checks.sql)
4. [004_age_reporting_views.sql](../../004_age_reporting_views.sql)

Follow [RUNBOOK.md](../../../../docs/RUNBOOK.md) for dependencies, destructive refresh boundaries, file access and failure handling. Existing historical logs are indexed in historical evidence (removed; prior versions remain in Git history).

## 8. Limitations and downstream use

Q8/Q10 concern/action item meanings are still partly unverified. Aggregate differences between independent samples cannot be interpreted as paired parent-child disagreement.

See [INTEGRATION.md](../../../docs/final_mart/INTEGRATION.md) before attaching group context; storage in Gold does not make a field an approved model input.
