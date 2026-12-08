# SQL documentation index

Use the same contract for each dataset: **source/grain → Bronze load and profile → Silver transformations and checks → Gold facts/dimensions/marts → lineage/validation → EDA and ML handoff**. This mirrors [Unit 2 Bronze](../references/Lecture%2002%20(1).pdf), [Unit 3 Silver](../references/Lecture%2003%20Presentation.pdf), [Unit 4 Gold](../references/Lecture%2004%20Presentation.pdf), [Unit 5 OLAP/SQL EDA](../references/Lecture%2005%20Presenation.pdf), and labs 3–5 in `docs/references/`. The links below identify executable SQL; this index does not assert those queries passed on the current instance.

| Dataset | Contract |
|---|---|
| FL579 youth and parent | [FL579.md](FL579.md) |
| UKHLS Wave 15 | [UKHLS.md](UKHLS.md) |
| Mendeley cognitive survey and interruption tasks | [COGNITIVE_AND_INTERRUPTION.md](COGNITIVE_AND_INTERRUPTION.md) |
| Cross-study final mart | [FINAL_MART.md](FINAL_MART.md) |

Execution order and database context are in [the integration catalog](../AGE_COHORT_INTEGRATION_CATALOG.md). Before any refresh, use source-specific database context and server-readable file locations; the present notes are read-only traceability, not a migration.
