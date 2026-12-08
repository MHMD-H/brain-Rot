# Cross-study final mart

## Source and grain

Five analytical marts feed an integrated youth × CRT tier × interruption-task scenario row. Without a CRT/RT match, the youth retains a single row. Other sources are independent group summaries, not individual joins.

## Bronze — load and profile

Follow the source-specific [FL579](FL579.md), [UKHLS](UKHLS.md), and [cognitive/experiment](COGNITIVE_AND_INTERRUPTION.md) contracts. The final mart does not introduce a new Bronze input.

## Silver — standardize and validate

Source-specific Silver validation and comparable age staging precede integration. `silver.v_integrated_age_measure` is a compatible age measure stack, not person linkage. See [integration catalog](../AGE_COHORT_INTEGRATION_CATALOG.md).

## Gold — facts, dimensions and mart

[`008_five_source_final_mart.sql`](../../sql/gold/008_five_source_final_mart.sql) defines `main-db.gold.v_five_source_final_mart`. Parent matches use age/country/gender/social-use; UKHLS age/gender; Mendeley age/gender/social-hour band/CRT tier; interruption task/RT group. Match flags record availability. IDs and group counts are retained for audit, not predictive features.

## Lineage and validation

Five Gold analytical views → source-group CTE summaries → final mart scenario rows → 55-column V1 CSV → [preprocessing and evaluation](../FINAL_ANALYSIS.md). Current CSV shape and fingerprint were checked locally; a fresh SQL Server reconciliation is still required before describing the V1 export as live validated Gold.

## EDA and ML handoff

The [unified report](../FINAL_ANALYSIS.md) details filters, repeated rows, CV, six binary model evaluations, and three clustering runs. The Streamlit EDA page provides V1 cohort/Q7/duration/missingness filters; it labels separate historical SQL Gold EDA. Model inference is hypothetical and the LLM only interprets saved metrics and predictions.
