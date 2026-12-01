USE [main-db];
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

    ) rec;

    SELECT check_id, check_name, target_table, violation_count, check_status
    FROM #gold_quality_checks
    ORDER BY check_id;


END;
GO

EXEC gold.validate_nature_gold;
GO
