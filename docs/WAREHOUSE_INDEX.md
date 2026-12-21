# Warehouse documentation navigation

The documentation lives **beside each dataset in each SQL layer**, inside its `docs` folder. This page is navigation only; there is no centralized duplicate source-document bundle.

| Dataset | Bronze | Silver | Gold | Source-to-Gold |
|---|---|---|---|---|
| FL579 youth | [Bronze](../sql/bronze/flash_eurobarometer_579/docs/youth/README.md) | [Silver](../sql/silver/flash_eurobarometer_579/docs/youth/README.md) | [Gold](../sql/gold/flash_eurobarometer_579/docs/youth/README.md) | [Lineage](../sql/gold/flash_eurobarometer_579/docs/youth/LINEAGE.md) |
| FL579 parents | [Bronze](../sql/bronze/flash_eurobarometer_579/docs/parents/README.md) | [Silver](../sql/silver/flash_eurobarometer_579/docs/parents/README.md) | [Gold](../sql/gold/flash_eurobarometer_579/docs/parents/README.md) | [Lineage](../sql/gold/flash_eurobarometer_579/docs/parents/LINEAGE.md) |
| UKHLS Wave 15 | [Bronze](../sql/bronze/brain-Rot-Phase1-UKHLS/docs/README.md) | [Silver](../sql/silver/brain-Rot-Phase2-Silver-UKHLS/docs/README.md) | [Gold](../sql/gold/brain-Rot-Phase3-Gold-UKHLS/docs/README.md) | [Lineage](../sql/gold/brain-Rot-Phase3-Gold-UKHLS/docs/LINEAGE.md) |
| Mendeley survey | [Bronze](../sql/bronze/nature_cognitive/docs/mendeley/README.md) | [Silver](../sql/silver/nuture_data/docs/mendeley/README.md) | [Gold](../sql/gold/nuture_data/docs/mendeley/README.md) | [Lineage](../sql/gold/nuture_data/docs/mendeley/LINEAGE.md) |
| Interruption experiment | [Bronze](../sql/bronze/nature_cognitive/docs/interruption/README.md) | [Silver](../sql/silver/nuture_data/docs/interruption/README.md) | [Gold](../sql/gold/nuture_data/docs/interruption/README.md) | [Lineage](../sql/gold/nuture_data/docs/interruption/LINEAGE.md) |

Shared source scripts have separate youth/parents or Mendeley/interruption documentation subfolders. Physical column/type and object inventories are in each dataset's layer-level `docs` folder. Original FL579 code/answer and Silver projection CSVs remain single maintained files beside the SQL.

## Shared pipeline references

- [Architecture](../sql/docs/ARCHITECTURE.md)
- [Execution runbook](../sql/docs/RUNBOOK.md)
- [Deliverables and remaining checks](../sql/docs/DELIVERABLES.md)
- [Final mart: 62-column SQL contract and catalog](../sql/gold/docs/final_mart/README.md)
- [Integration keys and assumptions](../sql/gold/docs/final_mart/INTEGRATION.md)
- [Feature derivations: activities and screen-time difference](../sql/silver/flash_eurobarometer_579/docs/youth/FEATURE_EXPANSION.md)
- [SQL validation boundary](../sql/gold/docs/final_mart/VALIDATION.md)
- [Analytical handoff](../sql/gold/docs/ANALYTICAL_HANDOFF.md)
- [Executed V2 model comparisons](FINAL_ANALYSIS_V2.md)

New derived Smartphone features were withdrawn. Original source SD3 data is preserved in raw/typed source tables. The full local V2 export has been verified: 62 columns, 23,553 scenarios, 10,047 youths. Downstream V2 EDA and modeling now use [the organized preprocessing protocol](../backend/src/model/final_mart_prediction/preprocessing/V2_PROTOCOL.md), retaining the existing transformation policy. Only current V2 fitted artifacts are retained. Live SQL reconciliation is still pending. Old centralized duplicate docs remain removed; prior tracked versions are in Git history.
