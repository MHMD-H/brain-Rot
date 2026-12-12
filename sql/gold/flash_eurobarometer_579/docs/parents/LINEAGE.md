# FL579 parent — source-to-Gold lineage

**Version:** 2026-12-12. All current objects target `[main-db]`; independent source IDs remain scoped.

| Step | Object / source | Rule / grain |
|---|---|---|
| Source | ZA9166_parents_v1-0-0.csv (162 columns) | one parent response about a reported child |
| Bronze | bronze.eb_fl579_parents | raw preservation; file/batch metadata |
| Silver | silver.eb_fl579_parents; silver.v_eb_parent_reported_child_16_18 | reported child's age 16-18 from sd2, not parent's age d1 |
| Gold | gold.dim_eb_parents_participants; gold.fact_eb_parents_survey; gold.v_eb_parent_reported_child_16_18 | within-source fact/dimension joins; declared business grain |
| Final | gold.v_five_source_final_mart | youth anchor with independent group summaries; repeated scenarios |

## Meaning and reconciliation boundaries

- Parent participant dimension and fact join by participant_key; source reporting view obtains answers from parent Silver by participant_id.
- Final-mart parent averages group by child age, country, gender and social participation; response_count gives support, not a prediction feature.
- The youth match attaches an independent parent-group average. It does not identify a youth's parent or family.
- Keep parent Q6 perceived impact distinct from youth Q7; parent impact mean is excluded from the supervised feature contract.

## Field-level lineage

[feature_lineage.csv](../../../docs/final_mart/feature_lineage.csv) traces every final field. [schema_columns.csv](../schema_columns.csv) preserves declared types/constraints and the executable source path for each physical field. The original source catalogs retain answer and missing-value definitions.

## Evidence and limits

12,737 raw/Silver; 1,741 selected: historical source inspection / EDA 2026-12-02, not rechecked live. Current SQL execution remains unverified; see [VALIDATION.md](../../../docs/final_mart/VALIDATION.md).

Q8/Q10 concern/action item meanings are still partly unverified. Aggregate differences between independent samples cannot be interpreted as paired parent-child disagreement.
