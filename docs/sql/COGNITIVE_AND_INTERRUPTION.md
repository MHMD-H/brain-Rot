# Mendeley cognition and interruption tasks

## Source and grain

The survey has one respondent `ID` with media-use/cognition measures; interruption files have participant × task × phase observations and paired participant × task views. Their participants are independent from FL579 and UKHLS. See [source contract](../professor/bronze/source_contract_nature_cognitive.md).

## Bronze — load and profile

[`001_create_nature_bronze_tables.sql`](../../sql/bronze/nature_cognitive/tables/001_create_nature_bronze_tables.sql), [`002_load_nature_bronze.sql`](../../sql/bronze/nature_cognitive/load/002_load_nature_bronze.sql), and [`003_validate_profile_nature_bronze.sql`](../../sql/bronze/nature_cognitive/validation/003_validate_profile_nature_bronze.sql).

## Silver — standardize and validate

[`001_create_nature_silver_tables.sql`](../../sql/silver/nuture_data/001_create_nature_silver_tables.sql), [`002_transform_nature_silver.sql`](../../sql/silver/nuture_data/002_transform_nature_silver.sql), [`003_validate_nature_silver.sql`](../../sql/silver/nuture_data/003_validate_nature_silver.sql), and [`004_age_cohort_view.sql`](../../sql/silver/nuture_data/004_age_cohort_view.sql). Missing and RT definitions are detailed in the [Silver validation report](../professor/silver/nature_silver_validation_report.md).

## Gold — facts, dimensions and marts

[`001_create_nature_gold_tables.sql`](../../sql/gold/nuture_data/001_create_nature_gold_tables.sql) defines dimensional objects; [`002_build_nature_gold.sql`](../../sql/gold/nuture_data/002_build_nature_gold.sql) builds analyses; [`004_age_cohort_views.sql`](../../sql/gold/nuture_data/004_age_cohort_views.sql) exposes age and RT bands. [Gold catalog](../professor/gold/nature_gold_data_catalog.md) records measures and joins.

## Lineage and validation

Survey/experiment files → source-specific Bronze → typed Silver → Gold survey memory mart and interruption paired task view → independent group summaries in final mart. [`003_validate_nature_gold.sql`](../../sql/gold/nuture_data/003_validate_nature_gold.sql) defines Gold assertions; fresh execution is not claimed.

## EDA and ML handoff

CRT/RSpan and post-interruption RT/accuracy summaries enter Priority 2 as matched **group** descriptors. Gender source coding needs source-codebook confirmation; this does not establish shared identity. The experiment has no verified age. See [current report](../FINAL_ANALYSIS.md).
