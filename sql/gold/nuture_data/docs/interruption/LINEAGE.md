# Independent interruption experiment — source-to-Gold lineage

**Version:** 2026-12-12. All current objects target `[main-db]`; independent source IDs remain scoped.

| Step | Object / source | Rule / grain |
|---|---|---|
| Source | q.csv (questionnaire), acc.csv (accuracy), ddm.csv (parameters), rt.csv (stimulus trials) | questionnaire: participant; acc/ddm: participant x task x phase; rt: individual trial |
| Bronze | bronze.nature_q_raw; bronze.nature_acc_raw; bronze.nature_ddm_raw; bronze.nature_rt_raw | raw preservation; file/batch metadata |
| Silver | silver.nature_participant_questionnaire; silver.nature_task_results; silver.nature_trial_records | no row-level age filter: participant ages are absent from the supplied task tables |
| Gold | gold.dim_nature_participant; gold.dim_nature_task_phase; gold.fact_nature_task_performance; gold.v_nature_interruption_paired | within-source fact/dimension joins; declared business grain |
| Final | gold.v_five_source_final_mart | youth anchor with independent group summaries; repeated scenarios |

## Meaning and reconciliation boundaries

- Task-performance fact joins participant_sk and task_phase_sk; aggregate RT from responded trials under its documented success flags.
- Pair pre and post for the same participant and task; accuracy_delta = post - pre, RT delta = post - pre in seconds.
- RT tertiles are task-specific; lower RT is high speed. Final view matches those performance labels to independent Mendeley CRT tiers.
- This cross-study tier match is an analytical scenario assumption, not psychometric equivalence or person linkage.

## Field-level lineage

[feature_lineage.csv](../../../docs/final_mart/feature_lineage.csv) traces every final field. [schema_columns.csv](../schema_columns.csv) preserves declared types/constraints and the executable source path for each physical field. The original source catalogs retain answer and missing-value definitions.

## Evidence and limits

60 participants; 240 acc/ddm phase rows; 21,480 raw trials / 21,479 retained; 120 paired participant-tasks: historical source/EDA reports. Current SQL execution remains unverified; see [VALIDATION.md](../../../docs/final_mart/VALIDATION.md).

No documented row-level age/country/media-hours; do not call the cohort adolescents. Cohort conditions are assigned experiment groups, not preferred social-media platforms. Historical contract DOI s41598-025-92108-x is not verified provenance.
