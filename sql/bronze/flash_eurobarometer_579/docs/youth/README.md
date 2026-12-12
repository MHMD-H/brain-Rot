# FL579 youth — Bronze

**Contract version:** 2026-12-12 / Final Mart V2. **Database:** `[main-db]`.

## 1. Purpose and scope

Preserve the original source before analytical transformation.

**Source:** European Commission / GESIS ZA9166 v1.0.0; independent youth sample. **Access / provenance:** https://data.europa.eu/data/datasets/s3686_fl579_eng.

## 2. Inputs and outputs

Files: `ZA9166_youths_v1-0-0.csv (168 columns); .dta is the label/code provenance`.

Objects: `bronze.eb_fl579_youths`.

| Object declared by relevant scripts | Kind | SQL definition |
|---|---|---|
| bronze.load_log | TABLE | sql/bronze/flash_eurobarometer_579/table_eb_fl579.sql |
| bronze.eb_fl579_youths | TABLE | sql/bronze/flash_eurobarometer_579/table_eb_fl579.sql |
| bronze.eb_fl579_parents | TABLE | sql/bronze/flash_eurobarometer_579/table_eb_fl579.sql |

## 3. Grain, keys and population

**Source grain:** one youth survey response. **Business key:** source-local uniqid -> participant_id -> source_person_id.

**Analytical cohort:** respondent age 16-18; sd2 codes 4/5/6 or exact age labels.

## 4. Transformation and missing-value rules

1. Preserve every source response and original label; raw VARCHAR fields do not imply numeric meaning.
2. CSV includes one header, UTF-8, comma delimiter, quoted fields and CRLF; youth load is separate from parent load.
3. uniqid is local to the sample; serialid is reused across samples and must not create parent-child pairs.
4. Preserve all survey weights and field-level missing-code definitions; 99 is not a universal missing code.

## 5. Catalog and lineage

All declared physical columns and constraints are in [schema_columns.csv](../schema_columns.csv); the per-source path is in [LINEAGE.md](../../../../gold/flash_eurobarometer_579/docs/youth/LINEAGE.md). Final measures and roles are in [final_mart_features.csv](../../../../gold/docs/final_mart/feature_catalog.csv).

Original question labels, codes, missing codes and weight scopes are in [columns.csv](../../columns.csv); exact Silver projections are in [fl579_silver_column_rules.csv](../../../../silver/flash_eurobarometer_579/fl579_silver_column_rules.csv). These CSVs are the single maintained copies, not duplicated handover snapshots.

## 6. Quality checks and reconciliation

Check key uniqueness, invalid ranges, NULLs, source/target row reconciliation and FK or join multiplicity. Do not sum trial rows and people. Cohort exclusions must be reported separately from rejected raw records.

**Recorded counts:** 26,297 raw/Silver; 10,646 age-16-18 Gold: historical inspection / EDA dated 2026-12-02, not a current SQL PASS.

Current execution evidence and pending checks: [VALIDATION.md](../../../../gold/docs/final_mart/VALIDATION.md). No current SQL PASS is asserted by this document.

## 7. Execution and audit evidence

1. [table_eb_fl579.sql](../../table_eb_fl579.sql)
2. [load_eb_fl579.sql](../../load_eb_fl579.sql)
3. [profile_validate_eb_fl579.sql](../../profile_validate_eb_fl579.sql)

Follow [RUNBOOK.md](../../../../docs/RUNBOOK.md) for dependencies, destructive refresh boundaries, file access and failure handling. Existing historical logs are indexed in historical evidence (removed; prior versions remain in Git history).

## 8. Limitations and downstream use

Selected Q6b/Q10 item texts remain partial until official item-level crosswalk verification. No causation or clinical diagnosis. FL579-specific redistribution terms and survey weight methodology still require source confirmation.

See [INTEGRATION.md](../../../../gold/docs/final_mart/INTEGRATION.md) before attaching group context; storage in Gold does not make a field an approved model input.
