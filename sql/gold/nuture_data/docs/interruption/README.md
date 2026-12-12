# Independent interruption experiment — Gold

**Contract version:** 2026-12-12 / Final Mart V2. **Database:** `[main-db]`.

## 1. Purpose and scope

Publish explicitly grained analytical facts, dimensions and reporting views.

**Source:** Chiossi et al., CHI 2023; DaRUS dataset 3327 (2024) as supplied research provenance. **Access / provenance:** https://doi.org/10.18419/DARUS-3327.

## 2. Inputs and outputs

Files: `q.csv (questionnaire), acc.csv (accuracy), ddm.csv (parameters), rt.csv (stimulus trials)`.

Objects: `gold.dim_nature_participant; gold.dim_nature_task_phase; gold.fact_nature_task_performance; gold.v_nature_interruption_paired`.

| Object declared by relevant scripts | Kind | SQL definition |
|---|---|---|
| gold.nature_build_log | TABLE | sql/gold/nuture_data/001_create_nature_gold_tables.sql |
| gold.dim_nature_participant | TABLE | sql/gold/nuture_data/001_create_nature_gold_tables.sql |
| gold.dim_nature_task_phase | TABLE | sql/gold/nuture_data/001_create_nature_gold_tables.sql |
| gold.dim_nature_mendeley_respondent | TABLE | sql/gold/nuture_data/001_create_nature_gold_tables.sql |
| gold.fact_nature_task_performance | TABLE | sql/gold/nuture_data/001_create_nature_gold_tables.sql |
| gold.fact_nature_mendeley_cognition | TABLE | sql/gold/nuture_data/001_create_nature_gold_tables.sql |
| gold.build_nature_gold | PROCEDURE | sql/gold/nuture_data/002_build_nature_gold.sql |
| gold.validate_nature_gold | PROCEDURE | sql/gold/nuture_data/003_validate_nature_gold.sql |
| gold.v_nature_mendeley_age_18 | VIEW | sql/gold/nuture_data/004_age_cohort_views.sql |
| gold.v_nature_mendeley_memory_task_mart | VIEW | sql/gold/nuture_data/004_age_cohort_views.sql |
| gold.v_nature_experiment_pre_post | VIEW | sql/gold/nuture_data/004_age_cohort_views.sql |
| gold.v_nature_interruption_paired | VIEW | sql/gold/nuture_data/004_age_cohort_views.sql |
| gold.v_nature_interruption_paired_summary | VIEW | sql/gold/nuture_data/004_age_cohort_views.sql |
| gold.v_nature_interruption_rt_bands | VIEW | sql/gold/nuture_data/004_age_cohort_views.sql |

## 3. Grain, keys and population

**Source grain:** questionnaire: participant; acc/ddm: participant x task x phase; rt: individual trial. **Business key:** folder_id within experiment; acc/ddm composite folder_id x task x measure.

**Analytical cohort:** no row-level age filter: participant ages are absent from the supplied task tables.

## 4. Transformation and missing-value rules

1. Task-performance fact joins participant_sk and task_phase_sk; aggregate RT from responded trials under its documented success flags.
2. Pair pre and post for the same participant and task; accuracy_delta = post - pre, RT delta = post - pre in seconds.
3. RT tertiles are task-specific; lower RT is high speed. Final view matches those performance labels to independent Mendeley CRT tiers.
4. This cross-study tier match is an analytical scenario assumption, not psychometric equivalence or person linkage.

| Measure | Definition and unit |
|---|---|
| accuracy / accuracy_delta | proportion 0-1 / signed post-minus-pre difference |
| mean_rt_seconds / post_mean_rt_seconds | mean response time on responded trials, seconds |
| drift_rate / decision_bound / non_decision_time_sec | DDM measures kept under experiment definitions |
| interruption_participant_count / paired_task_count | support counts; not model predictors |

## 5. Catalog and lineage

All declared physical columns and constraints are in [schema_columns.csv](../schema_columns.csv); the per-source path is in [LINEAGE.md](LINEAGE.md). Final measures and roles are in [final_mart_features.csv](../../../docs/final_mart/feature_catalog.csv).

Source-field meanings and Gold measure definitions are in [COGNITIVE_RAW_COLUMNS.md](../../../../bronze/nature_cognitive/docs/SOURCE_COLUMNS.md) and [COGNITIVE_GOLD_COLUMNS.md](../COLUMN_DEFINITIONS.md). These technical appendices preserve inspected definitions; unverified gender/CRT/provenance assumptions remain flagged in the current contract.

## 6. Quality checks and reconciliation

Check key uniqueness, invalid ranges, NULLs, source/target row reconciliation and FK or join multiplicity. Do not sum trial rows and people. Cohort exclusions must be reported separately from rejected raw records.

**Recorded counts:** 60 participants; 240 acc/ddm phase rows; 21,480 raw trials / 21,479 retained; 120 paired participant-tasks: historical source/EDA reports.

Current execution evidence and pending checks: [VALIDATION.md](../../../docs/final_mart/VALIDATION.md). No current SQL PASS is asserted by this document.

## 7. Execution and audit evidence

1. [001_create_nature_gold_tables.sql](../../001_create_nature_gold_tables.sql)
2. [002_build_nature_gold.sql](../../002_build_nature_gold.sql)
3. [003_validate_nature_gold.sql](../../003_validate_nature_gold.sql)
4. [004_age_cohort_views.sql](../../004_age_cohort_views.sql)

Follow [RUNBOOK.md](../../../../docs/RUNBOOK.md) for dependencies, destructive refresh boundaries, file access and failure handling. Existing historical logs are indexed in historical evidence (removed; prior versions remain in Git history).

## 8. Limitations and downstream use

No documented row-level age/country/media-hours; do not call the cohort adolescents. Cohort conditions are assigned experiment groups, not preferred social-media platforms. Historical contract DOI s41598-025-92108-x is not verified provenance.

See [INTEGRATION.md](../../../docs/final_mart/INTEGRATION.md) before attaching group context; storage in Gold does not make a field an approved model input.
