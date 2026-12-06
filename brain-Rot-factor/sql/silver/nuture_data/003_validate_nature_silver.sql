/* =========================================================================
   Silver Layer - Step 3: Repeatable Validation Stored Procedure & Checks
   Dataset: Nature Cognitive Dataset
   Database: [brain rot]
   Save Path: C:\Users\ENG_AHMED\source\repos\MHMD-H\brain-Rot\sql\silver\003_validate_nature_silver.sql
   ========================================================================= */
USE [main-db];
GO

CREATE OR ALTER PROCEDURE silver.validate_nature_silver
AS
BEGIN
    SET NOCOUNT ON;

    DROP TABLE IF EXISTS #silver_quality_summary;

    CREATE TABLE #silver_quality_summary (
        check_id        INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        check_name      NVARCHAR(200) NOT NULL,
        target_table    NVARCHAR(128) NOT NULL,
        violation_count INT NOT NULL,
        check_status    VARCHAR(20) NOT NULL
    );

    INSERT INTO #silver_quality_summary (check_name, target_table, violation_count, check_status)
    SELECT
        check_name,
        target_table,
        violation_count,
        CASE WHEN violation_count = 0 THEN 'PASS' ELSE 'FAIL' END AS check_status
    FROM (
        SELECT N'1. Duplicate folder_id in Questionnaire' AS check_name,
               N'silver.nature_participant_questionnaire' AS target_table,
               COUNT(1) AS violation_count
        FROM (
            SELECT folder_id FROM silver.nature_participant_questionnaire
            GROUP BY folder_id HAVING COUNT(1) > 1
        ) d

        UNION ALL

        SELECT N'2. Orphan Task Results without Questionnaire Participant',
               N'silver.nature_task_results',
               COUNT(1)
        FROM silver.nature_task_results t
        LEFT JOIN silver.nature_participant_questionnaire q ON t.folder_id = q.folder_id
        WHERE q.folder_id IS NULL

        UNION ALL

        SELECT N'3. Orphan Trial Records without Questionnaire Participant',
               N'silver.nature_trial_records',
               COUNT(1)
        FROM silver.nature_trial_records r
        LEFT JOIN silver.nature_participant_questionnaire q ON r.folder_id = q.folder_id
        WHERE q.folder_id IS NULL

        UNION ALL

        SELECT N'4. Task Accuracy or Error Rate outside [0.0, 1.0]',
               N'silver.nature_task_results',
               COUNT(1)
        FROM silver.nature_task_results
        WHERE accuracy < 0.0 OR accuracy > 1.0
           OR error_rate < 0.0 OR error_rate > 1.0
           OR ABS((accuracy + error_rate) - 1.0) > 0.00001

        UNION ALL

        SELECT N'5. Unflagged NULL Reaction Time on Active Response Trial',
               N'silver.nature_trial_records',
               COUNT(1)
        FROM silver.nature_trial_records
        WHERE (is_response_recorded = 1 AND (rt_seconds IS NULL OR rt_seconds <= 0))
           OR (is_response_recorded = 0 AND is_timeout_missing_rt = 0)

        UNION ALL

        SELECT N'6. Out-of-Range RSPAN (>1.0) or N_TLX_Av (>100.0) in Clean Mendeley Table',
               N'silver.nature_mendeley_survey',
               COUNT(1)
        FROM silver.nature_mendeley_survey
        WHERE rspan_score < 0.0 OR rspan_score > 1.0
           OR n_tlx_av_score < 0.0 OR n_tlx_av_score > 100.0

        UNION ALL

        SELECT N'7. Unflagged Missing Age or VideoGames in Mendeley Table',
               N'silver.nature_mendeley_survey',
               COUNT(1)
        FROM silver.nature_mendeley_survey
        WHERE (age_years IS NULL AND is_age_missing = 0)
           OR (video_games_hours IS NULL AND is_videogames_missing = 0)

        UNION ALL

        SELECT N'8. Derived CRT Reflective Score Calculation Mismatch',
               N'silver.nature_mendeley_survey',
               COUNT(1)
        FROM silver.nature_mendeley_survey
        WHERE crt_reflective_score <> (3 - crt_intuitive_errors)
    ) checks;

    /* 1. Reconciliation Summary: Bronze Rows = Silver Accepted + Rejected + Duplicates */
    SELECT
        source_table,
        target_table,
        bronze_rows_read,
        silver_rows_accepted,
        rows_rejected,
        duplicate_rows_removed,
        (silver_rows_accepted + rows_rejected + duplicate_rows_removed) AS total_accounted_rows,
        reconciliation_status
    FROM (
        SELECT *,
               ROW_NUMBER() OVER (PARTITION BY target_table ORDER BY transform_id DESC) AS rn
        FROM silver.nature_transformation_log
        WHERE source_name = N'Nature_Cognitive'
    ) latest
    WHERE rn = 1
    ORDER BY target_table;

    /* 2. Quality Check Results (8 Checks = PASS) */
    SELECT check_id, check_name, target_table, violation_count, check_status
    FROM #silver_quality_summary
    ORDER BY check_id;

    /* 3. Participant Task Completion Distinction & Derived Cognitive Scores Summary */
    SELECT
        completion_status,
        tasks_completed_count,
        completed_ld_task,
        completed_pm_task,
        COUNT(1) AS participant_count,
        CAST(AVG(meta_total_score) AS DECIMAL(10,2)) AS avg_meta_total_score,
        CAST(AVG(ld_accuracy_delta) AS DECIMAL(10,4)) AS avg_ld_accuracy_delta,
        CAST(AVG(pm_accuracy_delta) AS DECIMAL(10,4)) AS avg_pm_accuracy_delta
    FROM silver.nature_participant_questionnaire
    GROUP BY completion_status, tasks_completed_count, completed_ld_task, completed_pm_task;

    /* 4. Trial-Level Preservation & Timeout Flag Distribution */
    SELECT
        task,
        measure,
        is_response_recorded,
        is_timeout_missing_rt,
        COUNT(1) AS trial_count,
        CAST(AVG(CASE WHEN is_response_recorded = 1 THEN rt_seconds END) AS DECIMAL(10,4)) AS avg_rt_seconds,
        CAST(AVG(CASE WHEN is_response_recorded = 1 THEN rt_milliseconds END) AS DECIMAL(10,2)) AS avg_rt_milliseconds
    FROM silver.nature_trial_records
    GROUP BY task, measure, is_response_recorded, is_timeout_missing_rt
    ORDER BY task, measure, is_response_recorded DESC;

    /* 5. Breakdown of Quarantined & Rejected Rows by Reason */
    SELECT
        source_table,
        target_table,
        rejection_category,
        rejection_reason,
        COUNT(1) AS quarantined_row_count
    FROM silver.nature_rejected_rows
    GROUP BY source_table, target_table, rejection_category, rejection_reason
    ORDER BY source_table, rejection_category;
END;
GO

EXEC silver.validate_nature_silver;
GO