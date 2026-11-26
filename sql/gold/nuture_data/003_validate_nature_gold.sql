USE [db_nuture];
GO

CREATE OR ALTER PROCEDURE gold.validate_nature_gold
AS
BEGIN
    SET NOCOUNT ON;

    DROP TABLE IF EXISTS #gold_quality_checks;

    CREATE TABLE #gold_quality_checks (
        check_id        INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        check_name      NVARCHAR(200) NOT NULL,
        target_table    NVARCHAR(128) NOT NULL,
        violation_count INT NOT NULL,
        check_status    VARCHAR(20) NOT NULL
    );

    INSERT INTO #gold_quality_checks (check_name, target_table, violation_count, check_status)
    SELECT
        check_name,
        target_table,
        violation_count,
        CASE WHEN violation_count = 0 THEN 'PASS' ELSE 'FAIL' END
    FROM (
        SELECT N'1. Duplicate folder_id or participant_sk in Participant Dimension' AS check_name,
               N'gold.dim_nature_participant' AS target_table,
               COUNT(1) AS violation_count
        FROM (
            SELECT folder_id FROM gold.dim_nature_participant
            GROUP BY folder_id HAVING COUNT(1) > 1
        ) d

        UNION ALL

        SELECT N'2. Orphan Task Fact Rows Missing Participant or Phase Dimension Key',
               N'gold.fact_nature_task_performance',
               COUNT(1)
        FROM gold.fact_nature_task_performance f
        LEFT JOIN gold.dim_nature_participant dp ON f.participant_sk = dp.participant_sk
        LEFT JOIN gold.dim_nature_task_phase dtp ON f.task_phase_sk = dtp.task_phase_sk
        WHERE dp.participant_sk IS NULL OR dtp.task_phase_sk IS NULL

        UNION ALL

        SELECT N'3. Orphan Mendeley Fact Rows Missing Respondent Dimension Key',
               N'gold.fact_nature_mendeley_cognition',
               COUNT(1)
        FROM gold.fact_nature_mendeley_cognition fm
        LEFT JOIN gold.dim_nature_mendeley_respondent dmr ON fm.respondent_sk = dmr.respondent_sk
        WHERE dmr.respondent_sk IS NULL

        UNION ALL

        SELECT N'4. Pre/Post Trial Count Mismatch Between Gold Fact and Silver Trials',
               N'gold.fact_nature_task_performance',
               CASE WHEN (SELECT SUM(total_trials_count) FROM gold.fact_nature_task_performance)
                       = (SELECT COUNT(1) FROM silver.nature_trial_records WHERE measure IN ('pre', 'post'))
                    THEN 0 ELSE 1 END

        UNION ALL

        SELECT N'5. Invalid or NULL Accuracy, Drift Rate, or Mean RT in Task Fact',
               N'gold.fact_nature_task_performance',
               COUNT(1)
        FROM gold.fact_nature_task_performance
        WHERE accuracy < 0.0 OR accuracy > 1.0
           OR drift_rate IS NULL
           OR mean_rt_seconds IS NULL
           OR mean_rt_seconds <= 0.0

        UNION ALL

        SELECT N'6. Out-of-Range RSPAN (>1.0) or N_TLX_Av (>100.0) in Mendeley Gold Fact',
               N'gold.fact_nature_mendeley_cognition',
               COUNT(1)
        FROM gold.fact_nature_mendeley_cognition
        WHERE rspan_score < 0.0 OR rspan_score > 1.0
           OR n_tlx_av_score < 0.0 OR n_tlx_av_score > 100.0

        UNION ALL

        SELECT N'7. Incomplete Interruption Impact Mart Rows (Expected 8 Group x Task Rows)',
               N'gold.mart_nature_interruption_impact',
               CASE WHEN (SELECT COUNT(1) FROM gold.mart_nature_interruption_impact
                          WHERE avg_accuracy_delta IS NOT NULL AND avg_drift_rate_delta IS NOT NULL) = 8
                    THEN 0 ELSE 1 END

        UNION ALL

        SELECT N'8. Incomplete Cross-Cohort Summary Mart Rows (Expected 6 Tier Rows)',
               N'gold.mart_nature_cohort_comparison_summary',
               CASE WHEN (SELECT COUNT(1) FROM gold.mart_nature_cohort_comparison_summary
                          WHERE avg_primary_media_score IS NOT NULL AND avg_cognitive_performance IS NOT NULL) = 6
                    THEN 0 ELSE 1 END
    ) q;

    SELECT
        gold_table,
        table_role,
        expected_rows,
        actual_rows,
        CASE WHEN expected_rows = actual_rows THEN 'MATCH' ELSE 'MISMATCH' END AS reconciliation_result
    FROM (
        SELECT N'gold.dim_nature_participant' AS gold_table,
               'DIMENSION' AS table_role,
               (SELECT COUNT(1) FROM silver.nature_participant_questionnaire) AS expected_rows,
               (SELECT COUNT(1) FROM gold.dim_nature_participant) AS actual_rows
        UNION ALL
        SELECT N'gold.dim_nature_task_phase',
               'DIMENSION',
               6,
               (SELECT COUNT(1) FROM gold.dim_nature_task_phase)
        UNION ALL
        SELECT N'gold.dim_nature_mendeley_respondent',
               'DIMENSION',
               (SELECT COUNT(1) FROM silver.nature_mendeley_survey),
               (SELECT COUNT(1) FROM gold.dim_nature_mendeley_respondent)
        UNION ALL
        SELECT N'gold.fact_nature_task_performance',
               'FACT',
               (SELECT COUNT(1) FROM silver.nature_task_results),
               (SELECT COUNT(1) FROM gold.fact_nature_task_performance)
        UNION ALL
        SELECT N'gold.fact_nature_mendeley_cognition',
               'FACT',
               (SELECT COUNT(1) FROM silver.nature_mendeley_survey),
               (SELECT COUNT(1) FROM gold.fact_nature_mendeley_cognition)
        UNION ALL
        SELECT N'gold.mart_nature_interruption_impact',
               'MART',
               8,
               (SELECT COUNT(1) FROM gold.mart_nature_interruption_impact)
        UNION ALL
        SELECT N'gold.mart_nature_cohort_comparison_summary',
               'MART',
               6,
               (SELECT COUNT(1) FROM gold.mart_nature_cohort_comparison_summary)
    ) rec;

    SELECT check_id, check_name, target_table, violation_count, check_status
    FROM #gold_quality_checks
    ORDER BY check_id;

    SELECT
        interrupt_group,
        task_code,
        task_name,
        participant_count,
        avg_pre_accuracy,
        avg_post_accuracy,
        avg_accuracy_delta,
        avg_pre_drift_rate,
        avg_post_drift_rate,
        avg_drift_rate_delta,
        avg_pre_rt_ms,
        avg_post_rt_ms,
        avg_rt_delta_ms
    FROM gold.mart_nature_interruption_impact
    ORDER BY task_code, interrupt_group;

    SELECT
        study_cohort_name,
        sub_group_label,
        participant_count,
        primary_media_metric_name,
        avg_primary_media_score,
        secondary_media_metric_name,
        avg_secondary_media_score,
        cognitive_metric_name,
        avg_cognitive_performance,
        workload_or_caution_metric,
        avg_workload_or_caution
    FROM gold.mart_nature_cohort_comparison_summary
    ORDER BY study_cohort_name, sub_group_label;
END;
GO

EXEC gold.validate_nature_gold;
GO