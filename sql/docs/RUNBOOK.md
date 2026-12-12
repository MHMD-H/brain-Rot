# Warehouse execution runbook

**Version:** V2 / 2026-12-12. **Target:** existing SQL Server database `[main-db]`. **Evidence:** record UTC time, instance/database, source file hashes and script revision for every run.

## 1. Purpose and execution boundaries

Two workflows are different: (a) first-time/full source refresh, and (b) the incremental V2 reporting-view change. Initial creation/population scripts include DROP/DELETE/TRUNCATE and must not be used as a harmless feature migration. This change has not executed destructive SQL or changed raw files.

Run from the repository root. Python dependencies for local export/validation are pandas and the existing project environment; no new package was introduced. SQL loading requires server-side file read permission, not merely permission on the SSMS client. Do not commit credentials, raw CSVs or fitted models.

## 2. Incremental V2 deployment on an existing warehouse

Review and execute these existing/new scripts in order against main-db:

1. `sql/silver/flash_eurobarometer_579/004_age_cohort_views.sql` — derives source features from existing typed responses.
2. `sql/gold/flash_eurobarometer_579/004_age_reporting_views.sql` — projects them through the youth view.
3. `sql/gold/008_five_source_final_mart.sql` — appends seven fields; existing source-group joins are unchanged.
4. `sql/gold/009_validate_final_mart_features.sql` — read-only assertions and aggregate evidence.

Capture final-row count, distinct youth IDs, match coverage and scenario signatures before and after. Same values are expected on an unchanged source snapshot; ROW_NUMBER alone is not a persistent comparison key. Refresh dependent cached view metadata/export tooling where needed, and explicitly select named fields for exports. Stop on any assertion error.

No Bronze reload, Silver physical table rebuild or Gold fact rebuild is required for this view-only extension.

## 3. Full build and source dependencies

Create/select an authorized development database named main-db first. `sql/setup/001_initialize_warehouse.sql` explicitly uses main-db; choosing another SSMS database does not override that USE. It creates schemas and shared metadata, not source data.

For each source, use the ordered script links in its Bronze/Silver/Gold contract:

| Dataset | Ordered contract |
|---|---|
| FL579 youth and parents (shared scripts) | [Bronze](../bronze/flash_eurobarometer_579/docs/youth/README.md), [Silver](../silver/flash_eurobarometer_579/docs/youth/README.md), [Gold](../gold/flash_eurobarometer_579/docs/youth/README.md) |
| UKHLS | [Bronze](../bronze/brain-Rot-Phase1-UKHLS/docs/README.md), [Silver](../silver/brain-Rot-Phase2-Silver-UKHLS/docs/README.md), [Gold](../gold/brain-Rot-Phase3-Gold-UKHLS/docs/README.md) |
| Mendeley and interruption (shared scripts) | [Bronze](../bronze/nature_cognitive/docs/mendeley/README.md), [Silver](../silver/nuture_data/docs/mendeley/README.md), [Gold](../gold/nuture_data/docs/mendeley/README.md) |

DDL and loader-procedure creation are not the same as loading or validating. Inspect each script's final statements: when it only defines a procedure, execute the corresponding procedure explicitly. Relevant names include `bronze.load_uk_indresp @file_path`, `bronze.load_nature_bronze @base_path`, and `silver.validate_nature_silver`. Supply real SQL Server-readable source locations. The FL579 loader currently contains machine-specific path variables: replace those in the execution copy/session, not the raw files.

After all source Silver 004 cohort views and source Gold views exist:

1. FL579 Silver `005_integrate_age_measure.sql` — comparable age-count stacking.
2. FL579 Gold `005_cross_study_age_staging.sql` — semantic age reporting.
3. FL579 Gold `006_validate_age_integration.sql` and `007_validate_four_business_marts.sql`.
4. Final Gold `008_five_source_final_mart.sql` and `009_validate_final_mart_features.sql`.

Run source validators after each load/transform/populate phase and stop on defects. Some legacy validators emit defect tables instead of THROW; inspect those outputs rather than trusting process exit code alone. SQL compatibility and syntax must be verified on the actual server.

## 4. SQL export and downstream boundary

After validation, export `gold.v_five_source_final_mart` with all 62 named columns. No Python enrichment script is needed. The supplied complete headerless V2 export has been verified locally against the explicit 62-column contract. Run `backend/src/eda/final_mart_v2_eda.py`, then `backend/src/model/final_mart_prediction/training/train_final_mart_v2.py --catboost-cpu` for the downstream protocol. The active loader uses the explicit V2 schema. Local verification does not replace live SQL validation.

For an existing deployment, `sql/gold/010_retire_obsolete_analysis_view.sql`
removes the retired analytical view without rebuilding source marts or changing
fact rows. This one-time cleanup is not a model-training step and has not been
executed as part of the local project cleanup.

## 5. Documentation and static checks

Run `python scripts/check_warehouse_docs.py` to inspect layer-local links, source coverage and SQL/canonical column agreement. This is a read-only static check, not SQL execution or model training. Old centralized documentation, stale local validation snapshots and the documentation archive were removed; prior tracked documents remain in Git history.

## 6. Rollback and data safety

Use Git history/diff for the prior three view definitions, apply them in dependency order only in the intended instance, and validate dependent consumers. Preserve the current source export and verified fitted artifacts. Do not truncate source tables to undo a reporting-view addition. Keep separate snapshot filenames; old model audit hashes must continue to identify the files that actually produced the scores.

## 7. Evidence capture

Save aggregate validator output with UTC, instance/database, SQL revision, input fingerprint, source/table counts, rejected counts, key/FK defects, coverage and NULL/range findings. A `BRAIN_ROT_GOLD_VALIDATED=1` flag is a deployment assertion, not proof; set it only after reviewing these checks on the same instance. Current known status: [VALIDATION.md](../gold/docs/final_mart/VALIDATION.md).

## 8. Troubleshooting and limits

Missing SQL connection: retain `pending_live` status and use the clearly labeled SQL definition and pending-execution status. Unknown source labels: preserve NULL and log the original source issue; do not assign guessed codes. Missing source files or codebook/license: document the missing artifact. Never substitute external group summaries as measured individual values.
