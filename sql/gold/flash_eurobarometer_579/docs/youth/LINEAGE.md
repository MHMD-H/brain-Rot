# FL579 youth — source-to-Gold lineage

**Version:** 2026-12-12. All current objects target `[main-db]`; independent source IDs remain scoped.

| Step | Object / source | Rule / grain |
|---|---|---|
| Source | ZA9166_youths_v1-0-0.csv (168 columns); .dta is the label/code provenance | one youth survey response |
| Bronze | bronze.eb_fl579_youths | raw preservation; file/batch metadata |
| Silver | silver.eb_fl579_youths; silver.v_eb_youth_16_18 | respondent age 16-18; sd2 codes 4/5/6 or exact age labels |
| Gold | gold.dim_eb_youths_participants; gold.fact_eb_youths_survey; gold.v_eb_youth_16_18 | within-source fact/dimension joins; declared business grain |
| Final | gold.v_five_source_final_mart | youth anchor with independent group summaries; repeated scenarios |

## Meaning and reconciliation boundaries

- Dimension participant_key joins fact participant_key 1:N by schema; the response grain should reconcile 1:1 to Silver participant_id for the current full-load snapshot.
- Reporting view also joins Silver by participant_id for survey measures; this is a documented within-source business-key join, not a materialized full measurement fact.
- Q7 five-category perceived impact is retained in Gold. Only the binary model groups 1/2 vs 4/5 and excludes 3; no target remapping is applied to warehouse source values.
- Seven new V2 columns are passed from Silver to the youth mart and appended to the final mart. They do not change join predicates, cohort membership or historical fitted feature sets.

## Field-level lineage

[feature_lineage.csv](../../../docs/final_mart/feature_lineage.csv) traces every final field. [schema_columns.csv](../schema_columns.csv) preserves declared types/constraints and the executable source path for each physical field. The original source catalogs retain answer and missing-value definitions.

## Evidence and limits

26,297 raw/Silver; 10,646 age-16-18 Gold: historical inspection / EDA dated 2026-12-02, not a current SQL PASS. Current SQL execution remains unverified; see [VALIDATION.md](../../../docs/final_mart/VALIDATION.md).

Selected Q6b/Q10 item texts remain partial until official item-level crosswalk verification. No causation or clinical diagnosis. FL579-specific redistribution terms and survey weight methodology still require source confirmation.
