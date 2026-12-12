# Warehouse architecture and dimensional design

**Version:** 2026-12-12 / V2. **Database:** `[main-db]`. **Status:** SQL implemented; current live deployment unverified.

## 1. Purpose and scope

Maintain five independently scoped analytical populations: FL579 youth, FL579 parents, UKHLS Wave 15, the independent Mendeley survey, and the interruption experiment. The objective is traceable analysis of digital consumption, perceived impact, loneliness and cognitive measures, without fabricating cross-study person identities.

All executable `USE` statements target `main-db`. References to db_fl579/db_uhkl/db_nuture in older documentation describe prior deployment snapshots, not the current execution contract. The existing `nuture_data` directory spelling is retained to avoid breaking source paths.

## 2. Layers and data flow

```mermaid
flowchart TD
  S["Source files and code metadata"] --> B["Bronze: source-preserving tables"]
  B --> V["Silver: typed responses and task rows"]
  V --> C["Cohort views and measure harmonization"]
  C --> G["Gold: source facts and dimensions"]
  G --> M["Five source-specific marts"]
  M --> F["Final youth-by-scenario mart"]
  M --> E["Source-specific EDA and BI"]
  F --> P["Grouped-youth supervised evaluation"]
```

Bronze is source-preserving, not one artificially joined table. UKHLS is a raw-line landing table because the supplied export exceeds SQL Server's ordinary physical-column limit. A complete raw Sparse Union requested literally in the course prompt is not implemented; the existing age-only UNION is a curated cohort comparison, not a full raw data lake union.

## 3. Facts, dimensions and cardinalities

| Source | Fact grain / object | Dimensions and keys | Reporting join |
|---|---|---|---|
| FL579 youth | response, `fact_eb_youths_survey` | `dim_eb_youths_participants`, `participant_key` | Reporting view joins fact/dimension and Silver on participant_id for question measures |
| FL579 parents | parent response, `fact_eb_parents_survey` | `dim_eb_parents_participants`, `participant_key` | Same within-source pattern; reported-child attributes are not youth links |
| UKHLS | person × wave, `loneliness_trends_mart` | eleven lookups: sex, age, region, marital, ethnicity, qualification, employment, health, loneliness, isolation, GHQ | Each fact FK targets one dimension row; reporting joins Silver by pidp + wave |
| Mendeley | survey response, `fact_nature_mendeley_cognition` | `dim_nature_mendeley_respondent`, respondent_sk | Cohort lookup by participant_id; age18 selected for final context |
| Interruption | participant × task × phase, `fact_nature_task_performance` | `dim_nature_participant`, participant_sk; `dim_nature_task_phase`, task_phase_sk | Pair pre/post for same participant/task before summarizing |

The FL579 physical facts primarily hold respondent linkage and weights; the reporting views obtain analytical answers from Silver. Do not claim all survey measures are physically stored in those facts. Actual column declarations and FK definitions are in the layer-local `docs/schema_columns.csv` for each source; use the [source navigation index](../../docs/WAREHOUSE_INDEX.md). The inventory beside this page covers shared/setup objects only.

## 4. New feature placement

Seven activity and total-screen fields are derived in Silver cohort 004, projected in youth Gold 004 and appended by final Gold 008. No Smartphone-derived field remains. Raw tables are unchanged. The complete local V2 export is verified, and offline EDA plus three all-youth modeling representations now use the 62-column contract. Original transformation policies are retained. Live database reconciliation remains pending.

Source fields already exist in Bronze and typed Silver. Silver cohort view 004 derives the seven deterministic features. Youth Gold reporting view 004 projects them. Final Gold 008 appends them after the original 55 fields. No ingestion or physical Bronze change is needed. No join predicate or target code changes.

## 5. Integration and semantic boundaries

Within-source FK joins and cross-study group matching are different operations. [INTEGRATION.md](../gold/docs/final_mart/INTEGRATION.md) specifies the latter, including the unverified Mendeley gender mapping and CRT-to-RT tier assumption. [FINAL_MART.md](../gold/docs/final_mart/README.md) defines analytical grain and the model boundary.

## 6. Governance and verification

Keep restricted files, identifiers, exports and models outside Git; retain aggregate reports and schema/code documentation. File hashes, batch IDs, database context and run timestamp are required for execution evidence. A diagram or DDL inventory does not prove current counts, FK integrity or source identity.

## 7. Execution

Use [RUNBOOK.md](RUNBOOK.md). Initial source DDL and full-refresh scripts can drop/truncate/reload data; they are not routine view-only updates. Current validation status is in [VALIDATION.md](../gold/docs/final_mart/VALIDATION.md).

## 8. Limits

One UKHLS wave does not support trends. Cognitive group means are not observed youth traits. Current supervised inference is binary Q7 on a matched age18 subset. Raw Sparse Union, full Colab orchestration and current live SQL reconciliation remain explicit delivery gaps, not implemented claims.
