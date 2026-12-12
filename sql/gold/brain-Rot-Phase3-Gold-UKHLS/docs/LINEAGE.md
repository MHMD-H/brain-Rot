# UKHLS Wave 15 — source-to-Gold lineage

**Version:** 2026-12-12. All current objects target `[main-db]`; independent source IDs remain scoped.

| Step | Object / source | Rule / grain |
|---|---|---|
| Source | o_indresp.csv; UTF-8 semicolon file, two header lines, 3,483 positions in the inspected export | one person x survey wave |
| Bronze | bronze.uk_indresp_raw; bronze.v_uk_indresp_load | raw preservation; file/batch metadata |
| Silver | silver.ukhls_person_wave; silver.v_ukhls_16_18 | derived respondent age o_age_dv / age_dv between 16 and 18 |
| Gold | gold.loneliness_trends_mart; eleven lookup dimensions; gold.v_ukhls_16_18 | within-source fact/dimension joins; declared business grain |
| Final | gold.v_five_source_final_mart | youth anchor with independent group summaries; repeated scenarios |

## Meaning and reconciliation boundaries

- Person-wave fact uses sex, age-group, region, marital, ethnicity, qualification, employment, health, loneliness, isolation and GHQ severity dimensions.
- Validate dimension foreign keys and person-wave uniqueness before applying final group averages.
- Final group is age x gender; country is deliberately not a join key. UK wellbeing means are independent context for EU respondents.
- The object name loneliness_trends_mart is historical; one loaded wave supports cross-sectional summaries only.

## Field-level lineage

[feature_lineage.csv](../../docs/final_mart/feature_lineage.csv) traces every final field. [schema_columns.csv](schema_columns.csv) preserves declared types/constraints and the executable source path for each physical field. The original source catalogs retain answer and missing-value definitions.

## Evidence and limits

14,870 raw lines including two headers; 14,868 responses; 510 selected: historical inspection / EDA 2026-12-02. Current SQL execution remains unverified; see [VALIDATION.md](../../docs/final_mart/VALIDATION.md).

Wave 15 only; no longitudinal trend. Current source version and license require source-specific checks. Historical 14,868-row PASS is not a current instance validation. UK context is not an individual measurement on FL579 youth.
