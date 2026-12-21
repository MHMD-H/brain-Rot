# Independent Mendeley cognitive survey — source-to-Gold lineage

**Version:** 2026-12-12. All current objects target `[main-db]`; independent source IDs remain scoped.

| Step | Object / source | Rule / grain |
|---|---|---|
| Source | mendeley_data.csv.csv; 12 original fields; historical SHA-256 47bc18022fb4e59c184105dd445bddb12cd2e68232ca0600dbc401f00df1b037 | one independent survey respondent |
| Bronze | bronze.nature_mendeley_raw | raw preservation; file/batch metadata |
| Silver | silver.nature_mendeley_survey; silver.v_nature_mendeley_age_18 | age 18 only for final-mart context; all valid ages retained in full Silver/Gold |
| Gold | gold.dim_nature_mendeley_respondent; gold.fact_nature_mendeley_cognition; gold.v_nature_mendeley_memory_task_mart | within-source fact/dimension joins; declared business grain |
| Final | gold.v_five_source_final_mart | youth anchor with independent group summaries; repeated scenarios |

## Meaning and reconciliation boundaries

- Respondent dimension and cognition fact join on respondent_sk; cohort view further joins by participant_id to retain valid age-18 responses.
- Group by age, gender, floor(daily social-media hours) and CRT low/medium/high; average CRT and RSPAN within each group.
- Attach group summaries by youth age/gender/hour-band, not by identity. More than one CRT tier can match a youth.
- Small group support and assumed gender coding are limitations; group values are not individual cognitive measurements.

## Field-level lineage

[feature_lineage.csv](../../../docs/final_mart/feature_lineage.csv) traces every final field. [schema_columns.csv](../schema_columns.csv) preserves declared types/constraints and the executable source path for each physical field. The original source catalogs retain answer and missing-value definitions.

## Evidence and limits

321 raw; 306 valid; 48 raw age-18 / 47 retained: historical source inspections, not fresh SQL counts. Current SQL execution remains unverified; see [VALIDATION.md](../../../docs/final_mart/VALIDATION.md).

Source DOI/license and codebook unresolved; gender mapping and CRT interpretation provisional. Age-18 n=47 is small. These records are independent of Chiossi participants and FL579 youths.
