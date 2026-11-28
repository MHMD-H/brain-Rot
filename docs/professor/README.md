# Professor evidence bundle

Start with the [deliverables checklist](../PROFESSOR_DELIVERABLES.md) and the [five-view source-to-Gold report](../AGE_COHORT_INTEGRATION_CATALOG.md#professors-five-view-traceability-report-28-november-2026). The [proposal](../PROJECT-PROPOSAL.md) records the original plan; its proposed sources and marts do not supersede the implemented views. The [star-schema diagram](../nature_star_schema_model.drawio) is supporting design evidence.

This folder collects **copies** of the source-specific documentation beside the SQL scripts, as of 28 November 2026. The files beside `sql/` remain authoritative for subsequent edits. Recopy changed originals before submission and preserve historical-run warnings; copying a report does not revalidate the current SQL Server instance.

## Bronze: sources, columns, loading and lineage

- FL579: [source inspection](bronze/inspection.md), [all source columns and labels](bronze/columns.csv).
- UKHLS: [source contract](bronze/source_contract_ukhls_wave15.md), [Wave 15 variable inventory](bronze/ukhls_wave15_o_indresp.md).
- Mendeley and experiment: [source contract](bronze/source_contract_nature_cognitive.md), [historical load validation](bronze/nature_bronze_validation_report.md).

## Silver: cleaning rules and quality

- FL579: [column rules](silver/fl579_silver_column_rules.csv), [defects](silver/fl579_silver_defects_report.md), [quality results](silver/fl579_silver_quality_results.md).
- UKHLS: [column rules](silver/silver_column_rules_ukhls.md), [defects](silver/silver_defects_report_ukhls.md), [historical quality results](silver/silver_quality_results_ukhls.md), [wave comparability](silver/silver_wave_comparability_ukhls.md), [weights and attrition](silver/silver_survey_weights_attrition.md).
- Mendeley and experiment: [historical Silver validation and rules](silver/nature_silver_validation_report.md).

## Gold: semantic definitions, features, joins and validation

- Across all five marts: [grains, business meaning, joins, lineage, measure definitions, and reconciliation plan](../AGE_COHORT_INTEGRATION_CATALOG.md#professors-five-view-traceability-report-28-november-2026).
- UKHLS: [architecture and dimension joins](gold/gold_architecture_design.md), [feature engineering](gold/gold_feature_engineering.md), [mining preparedness](gold/gold_datamining_preparedness.md), [historical validation report](gold/gold_quality_validation_results.md).
- Mendeley and experiment: [Gold catalog](gold/nature_gold_data_catalog.md), [lineage diagram](gold/nature_data_flow_lineage.drawio), [historical validation report](gold/nature_gold_validation_report.md).

## Evidence still to collect

- Dated SQL output from the current instance for Bronze, Silver, all five Gold views, grain/key uniqueness, and reconciliation; include the current database/instance name. The SQL assertion scripts remain under `sql/` and are linked in the [deliverables checklist](../PROFESSOR_DELIVERABLES.md).
- A reproducible EDA artifact with cohort labels, distributions, missingness, and measure ranges.
- Reproducible ML/AI implementation, feature selection, training/validation protocol, and evaluation results. No trained model or cluster interpretation is asserted by this bundle.
