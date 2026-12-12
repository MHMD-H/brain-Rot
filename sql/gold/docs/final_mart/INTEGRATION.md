# Integration specification and reconciliation

**Version:** V2 / 2026-12-12. **SQL authority:** `sql/gold/008_five_source_final_mart.sql`. **Status:** implemented, pending current SQL reconciliation.

## 1. Purpose and scope

Attach independent source-group context to a FL579 youth anchor. Every final row remains a youth-by-matched-scenario observation. There is no cross-study individual or parent-child identity key.

## 2. Inputs and outputs

Inputs are the youth, parent, UKHLS, age18 Mendeley and paired interruption Gold views. Output is `gold.v_five_source_final_mart`, 62 columns. Cohort-preserving source views remain available for independent analysis. Silver's `v_integrated_age_measure` stacks comparable age records with UNION ALL; it is neither the final predictive join nor a raw Sparse Union.

## 3. Keys, grain and cardinality

| Block | Group grain before join | Join predicate to the youth/scenario anchor | Expected multiplicity |
|---|---|---|---|
| Youth anchor | one fact/source response | valid usage_hours 0-24 | one original youth row |
| Parents | child age × country × child gender × social participation | same age/country/gender; participation = youth hours >0 | 0:1 group per youth |
| UKHLS | respondent age × gender | same age/gender; country not joined | 0:1 group per youth |
| Mendeley | age × gender × FLOOR(daily use hours) × CRT tier | same age/gender/FLOOR(youth hours) | 0:N CRT tier scenarios |
| Interruption | task × RT performance tier | RT tier label = Mendeley CRT tier label | 0:N tasks per matched tier |

All are LEFT JOINs. Missing source matches keep the youth with NULL external values and a zero match flag. Parent participation codes regular/occasional become yes; no becomes no; unresolved is excluded from the parent grouping. Final row IDs use ROW_NUMBER and may change after refreshing sources; preserve source youth ID and tier/task when comparing snapshots.

## 4. Mapping and comparability rules

| Concept | Mapping status | Rule |
|---|---|---|
| Age | source-specific comparable value | Youth/respondent age differs from parent's reported-child age; preserve subject |
| Social-media duration | related, not identical recall periods | FL579 typical school day vs Mendeley daily hours; unit hours does not establish identical construct |
| Parent total screen time | source-specific | Not youth social-media duration; no numerical hours match |
| UKHLS internet frequency | non-equivalent | Never convert o_netuse to media hours; no such hours input is present |
| Mendeley gender | unverified implementation assumption | Existing 1=female,2=male must be confirmed; do not claim codebook verification |
| CRT tier and RT speed tier | scenario assumption | Same low/medium/high label is not psychometric equivalence |
| Q7 and parent Q6 | related perceptions from different populations | Do not treat as matched respondents or identical observed outcome |

## 5. Field lineage and semantics

[feature_lineage.csv](feature_lineage.csv) traces all final fields. [EXPANSION.md](../../../silver/flash_eurobarometer_579/docs/youth/FEATURE_EXPANSION.md) covers the seven new youth-only fields: these are derived from the same source response in Silver and are stable across repeated scenarios. They do not introduce another independent-person match.

## 6. Validation contract

Required: source uniqueness at each declared group grain; youth anchor count; final row count; distinct final/youth IDs; matched and unmatched distinct youths per source; scenario distribution per youth; consistency of stable youth values across scenarios; source support counts; range/NULL checks; comparison with Silver and a captured pre-change snapshot. A unique final_mart_id alone does not validate person-level grain or absence of fan-out.

The revised SQL projection preserves the original 55-field prefix and joins. Current SQL row counts and coverage must be captured after deployment; no new local export is produced.

## 7. Execution and evidence

Build source cohort/reporting views before Gold 008; run source validators, FL579 Gold 006/007 and final Gold 009. See [RUNBOOK.md](../../../docs/RUNBOOK.md) and [VALIDATION.md](VALIDATION.md). All current objects use main-db; no live validation result is inferred from old multi-database records.

## 8. Limits and sensitivity

The fully matched model population is age18 only. Group summaries can repeat for many youths and across test/train youths; identity-disjoint evaluation does not test unseen source groups. Repeated rows are not independent people. Test the expanded youth-only vs youth-plus-external blocks on the same frozen split before attributing a gain to external integration.
