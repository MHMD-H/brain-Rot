# UKHLS Wave 15

## Source and grain

`o_indresp` individual response. Gold person-wave key is `pidp × wave_number`; Wave 15 includes a youth age 16–18 view. See [source contract](../professor/bronze/source_contract_ukhls_wave15.md).

## Bronze — load and profile

[`create_bronze_uk_indresp.sql`](../../sql/bronze/brain-Rot-Phase1-UKHLS/bronze/tables/create_bronze_uk_indresp.sql), [`load_bronze_uk_indresp.sql`](../../sql/bronze/brain-Rot-Phase1-UKHLS/bronze/load/load_bronze_uk_indresp.sql), and [`validate_bronze_uk_indresp.sql`](../../sql/bronze/brain-Rot-Phase1-UKHLS/bronze/tables/validation/validate_bronze_uk_indresp.sql) define ingestion and profiling. The validation file was moved within its source SQL tree in existing workspace changes; no data refresh is implied.

## Silver — standardize and validate

[`001_create_silver_ukhls.sql`](../../sql/silver/brain-Rot-Phase2-Silver-UKHLS/silver/001_create_silver_ukhls.sql), [`002_transform_silver_ukhls.sql`](../../sql/silver/brain-Rot-Phase2-Silver-UKHLS/silver/002_transform_silver_ukhls.sql), [`003_validate_silver_ukhls.sql`](../../sql/silver/brain-Rot-Phase2-Silver-UKHLS/silver/003_validate_silver_ukhls.sql), and [`004_age_cohort_view.sql`](../../sql/silver/brain-Rot-Phase2-Silver-UKHLS/silver/004_age_cohort_view.sql). Missing codes and weighting are described in [column rules](../professor/silver/silver_column_rules_ukhls.md) and [weight notes](../professor/silver/silver_survey_weights_attrition.md).

## Gold — facts, dimensions and marts

[`001_create_gold_ukhls.sql`](../../sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/001_create_gold_ukhls.sql) and [`002_populate_gold_ukhls.sql`](../../sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/002_populate_gold_ukhls.sql) define/load facts and dimensions; [`004_gold_views_datamining.sql`](../../sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/004_gold_views_datamining.sql) and [`005_age_cohort_view.sql`](../../sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/005_age_cohort_view.sql) provide analysis views. Loneliness and GHQ scores are source-specific; Internet use frequency is not social-media hours.

## Lineage and validation

Source person-wave → Bronze → Silver standardized person-wave → Gold dimension/fact → `gold.v_ukhls_16_18` → age/gender group summaries in final mart. [`003_validate_gold_ukhls.sql`](../../sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/003_validate_gold_ukhls.sql) is the Gold check. Current SQL Server result is unverified.

## EDA and ML handoff

Only group averages of loneliness/GHQ for matched age/gender groups enter the integrated V1 prediction. They are not measurements of FL579 youths. See [current report](../FINAL_ANALYSIS.md).
