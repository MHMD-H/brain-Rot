# Current SQL validation status

**Status:** pending live execution. This revision changes only SQL definitions and documentation and restores the earlier preprocessing/loader/notebook changes.

## Static checks

`python scripts/check_warehouse_docs.py` verifies distributed docs coverage, local links, the 62-field catalog/lineage, SQL projection order and removal of derived Smartphone fields. These checks do not execute SQL Server or prove source counts.

## Required execution evidence

After the user deploys Silver 004, youth Gold 004 and final Gold 008, run [009](../../009_validate_final_mart_features.sql) and source validators. Capture instance/database, UTC time, source versions, source/final counts, key/FK defects, NULL/ranges, distinct youths, scenario multiplicity and before/after reconciliation.

Historical V1 outputs remain historical: 23,553 rows / 10,047 youths in the previous local export. This revised 62-column SQL view has not been re-exported or reconciled. The previous generated 64-column CSV, local audits and helper tools were removed because they no longer describe the requested workflow.

Existing training scores were not rerun. The old test suite's missing training.split_youth import remains a pre-existing defect; no successful runtime suite is asserted here. See [integration assumptions](INTEGRATION.md).
