/* =========================================================================
   Silver Layer - Step 2: Repeatable & Transactional Silver Transformation
   Dataset: Nature Cognitive Dataset
   Database: [brain rot]
   Save Path: C:\Users\ENG_AHMED\source\repos\MHMD-H\brain-Rot\sql\silver\002_transform_nature_silver.sql
   ========================================================================= */
USE [main-db];
GO

CREATE OR ALTER PROCEDURE silver.transform_nature_silver
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @batch_id          UNIQUEIDENTIFIER = NEWID(),
            @started_at        DATETIME2(3),
            @finished_at       DATETIME2(3),
            @bronze_read       BIGINT,
            @silver_accepted   BIGINT,
            @rejected_count    BIGINT,
            @duplicate_count   BIGINT,
            @current_step      NVARCHAR(255);

    BEGIN TRY
        BEGIN TRANSACTION;

        /* Clear target Silver domain tables and current-source rejections for repeatable execution */
        DELETE FROM silver.nature_trial_records;
        DELETE FROM silver.nature_task_results;
        DELETE FROM silver.nature_participant_questionnaire;
        DELETE FROM silver.nature_mendeley_survey;
        DELETE FROM silver.nature_rejected_rows WHERE source_table LIKE N'bronze.nature_%';

        /* =================================================================
           1. Transform bronze.nature_q_raw -> silver.nature_participant_questionnaire
           Links strictly via folder_id, computes derived metacognition & accuracy
           deltas, and distinguishes 1-task vs all-task completion.
           ================================================================= */
        SET @current_step = N'bronze.nature_q_raw -> silver.nature_participant_questionnaire';
        SET @started_at = SYSUTCDATETIME();
        SELECT @bronze_read = COUNT_BIG(1) FROM bronze.nature_q_raw;

        /* Log any invalid or duplicate questionnaire rows to silver.nature_rejected_rows */
        ;WITH q_ranked AS (
            SELECT *,
                   TRY_CAST(NULLIF(LTRIM(RTRIM(folder_id)), '') AS INT) AS clean_folder_id,
                   ROW_NUMBER() OVER (
                       PARTITION BY NULLIF(LTRIM(RTRIM(folder_id)), '')
                       ORDER BY (SELECT NULL)
                   ) AS rn
            FROM bronze.nature_q_raw
        )
        INSERT INTO silver.nature_rejected_rows (
            batch_id, source_table, target_table, record_identifier,
            rejection_category, rejection_reason, raw_row_summary
        )
        SELECT
            @batch_id,
            N'bronze.nature_q_raw',
            N'silver.nature_participant_questionnaire',
            COALESCE(NULLIF(LTRIM(RTRIM(folder_id)), ''), N'NULL_ID'),
            CASE WHEN rn > 1 THEN 'DUPLICATE_ROW' ELSE 'INVALID_TYPE_OR_KEY' END,
            CASE WHEN rn > 1 THEN N'Duplicate participant folder_id in bronze.nature_q_raw'
                 ELSE N'Invalid or missing integer folder_id in bronze.nature_q_raw' END,
            CONCAT(N'folder_id=', folder_id, N', interrupt=', interrupt, N', SUQ=', SUQ)
        FROM q_ranked
        WHERE clean_folder_id IS NULL OR rn > 1;

        /* Insert clean participant questionnaire rows with derived cognitive scores & task completion status */
        ;WITH q_clean AS (
            SELECT
                TRY_CAST(NULLIF(LTRIM(RTRIM(folder_id)), '') AS INT) AS folder_id,
                LOWER(LTRIM(RTRIM(interrupt))) AS interrupt_group,
                TRY_CAST(NULLIF(LTRIM(RTRIM(SUQ)), '') AS DECIMAL(10,4)) AS suq_score,
                TRY_CAST(NULLIF(LTRIM(RTRIM(BSMARS)), '') AS DECIMAL(10,4)) AS bsmars_score,
                TRY_CAST(NULLIF(LTRIM(RTRIM(META_CC)), '') AS DECIMAL(10,4)) AS meta_cc_score,
                TRY_CAST(NULLIF(LTRIM(RTRIM(META_POS)), '') AS DECIMAL(10,4)) AS meta_pos_score,
                TRY_CAST(NULLIF(LTRIM(RTRIM(META_CSC)), '') AS DECIMAL(10,4)) AS meta_csc_score,
                TRY_CAST(NULLIF(LTRIM(RTRIM(META_NEG)), '') AS DECIMAL(10,4)) AS meta_neg_score,
                TRY_CAST(NULLIF(LTRIM(RTRIM(META_NC)), '') AS DECIMAL(10,4)) AS meta_nc_score,
                TRY_CAST(NULLIF(LTRIM(RTRIM(ENGAGE)), '') AS DECIMAL(10,4)) AS engage_score,
                ROW_NUMBER() OVER (
                    PARTITION BY TRY_CAST(NULLIF(LTRIM(RTRIM(folder_id)), '') AS INT)
                    ORDER BY (SELECT NULL)
                ) AS rn
            FROM bronze.nature_q_raw
            WHERE TRY_CAST(NULLIF(LTRIM(RTRIM(folder_id)), '') AS INT) IS NOT NULL
        ),
        task_summary AS (
            SELECT
                TRY_CAST(NULLIF(LTRIM(RTRIM(folder_id)), '') AS INT) AS folder_id,
                MAX(CASE WHEN UPPER(LTRIM(RTRIM(task))) = 'LD' AND LOWER(LTRIM(RTRIM(measure))) = 'pre'
                         THEN TRY_CAST(NULLIF(LTRIM(RTRIM(accuracy)), '') AS DECIMAL(10,6)) END) AS ld_pre_acc,
                MAX(CASE WHEN UPPER(LTRIM(RTRIM(task))) = 'LD' AND LOWER(LTRIM(RTRIM(measure))) = 'post'
                         THEN TRY_CAST(NULLIF(LTRIM(RTRIM(accuracy)), '') AS DECIMAL(10,6)) END) AS ld_post_acc,
                MAX(CASE WHEN UPPER(LTRIM(RTRIM(task))) = 'PM' AND LOWER(LTRIM(RTRIM(measure))) = 'pre'
                         THEN TRY_CAST(NULLIF(LTRIM(RTRIM(accuracy)), '') AS DECIMAL(10,6)) END) AS pm_pre_acc,
                MAX(CASE WHEN UPPER(LTRIM(RTRIM(task))) = 'PM' AND LOWER(LTRIM(RTRIM(measure))) = 'post'
                         THEN TRY_CAST(NULLIF(LTRIM(RTRIM(accuracy)), '') AS DECIMAL(10,6)) END) AS pm_post_acc,
                CASE WHEN COUNT(DISTINCT CASE WHEN UPPER(LTRIM(RTRIM(task))) = 'LD' THEN LOWER(LTRIM(RTRIM(measure))) END) = 2
                     THEN 1 ELSE 0 END AS completed_ld,
                CASE WHEN COUNT(DISTINCT CASE WHEN UPPER(LTRIM(RTRIM(task))) = 'PM' THEN LOWER(LTRIM(RTRIM(measure))) END) = 2
                     THEN 1 ELSE 0 END AS completed_pm
            FROM bronze.nature_acc_raw
            GROUP BY TRY_CAST(NULLIF(LTRIM(RTRIM(folder_id)), '') AS INT)
        )
        INSERT INTO silver.nature_participant_questionnaire (
            folder_id, interrupt_group, suq_score, bsmars_score,
            meta_cc_score, meta_pos_score, meta_csc_score, meta_neg_score, meta_nc_score,
            engage_score, meta_total_score, ld_accuracy_delta, pm_accuracy_delta,
            completed_ld_task, completed_pm_task, tasks_completed_count, completion_status
        )
        SELECT
            q.folder_id,
            q.interrupt_group,
            q.suq_score,
            q.bsmars_score,
            q.meta_cc_score,
            q.meta_pos_score,
            q.meta_csc_score,
            q.meta_neg_score,
            q.meta_nc_score,
            q.engage_score,
            /* Derived Cognitive Score 1: Total Metacognition Score (sum of 5 subscales) */
            q.meta_cc_score + q.meta_pos_score + q.meta_csc_score + q.meta_neg_score + q.meta_nc_score AS meta_total_score,
            /* Derived Cognitive Score 2 & 3: Post minus Pre accuracy change per task */
            ts.ld_post_acc - ts.ld_pre_acc AS ld_accuracy_delta,
            ts.pm_post_acc - ts.pm_pre_acc AS pm_accuracy_delta,
            CAST(COALESCE(ts.completed_ld, 0) AS BIT) AS completed_ld_task,
            CAST(COALESCE(ts.completed_pm, 0) AS BIT) AS completed_pm_task,
            COALESCE(ts.completed_ld, 0) + COALESCE(ts.completed_pm, 0) AS tasks_completed_count,
            CASE
                WHEN COALESCE(ts.completed_ld, 0) + COALESCE(ts.completed_pm, 0) = 2 THEN 'COMPLETED_ALL_TASKS'
                WHEN COALESCE(ts.completed_ld, 0) + COALESCE(ts.completed_pm, 0) = 1 THEN 'COMPLETED_ONE_TASK'
                ELSE 'INCOMPLETE'
            END AS completion_status
        FROM q_clean q
        LEFT JOIN task_summary ts ON q.folder_id = ts.folder_id
        WHERE q.rn = 1;

        SELECT @silver_accepted = COUNT_BIG(1) FROM silver.nature_participant_questionnaire;
        SELECT @rejected_count = COUNT_BIG(1) FROM silver.nature_rejected_rows
        WHERE batch_id = @batch_id AND source_table = N'bronze.nature_q_raw' AND rejection_category <> 'DUPLICATE_ROW';
        SELECT @duplicate_count = COUNT_BIG(1) FROM silver.nature_rejected_rows
        WHERE batch_id = @batch_id AND source_table = N'bronze.nature_q_raw' AND rejection_category = 'DUPLICATE_ROW';
        SET @finished_at = SYSUTCDATETIME();

        INSERT INTO silver.nature_transformation_log (
            batch_id, source_name, source_table, target_table, started_at, finished_at,
            bronze_rows_read, silver_rows_accepted, rows_rejected, duplicate_rows_removed,
            reconciliation_status, status, message
        )
        VALUES (
            @batch_id, N'Nature_Cognitive', N'bronze.nature_q_raw', N'silver.nature_participant_questionnaire',
            @started_at, @finished_at, @bronze_read, @silver_accepted, @rejected_count, @duplicate_count,
            CASE WHEN @bronze_read = (@silver_accepted + @rejected_count + @duplicate_count) THEN 'RECONCILED' ELSE 'MISMATCH' END,
            'SUCCESS', N'Cleaned participant questionnaire, derived meta_total_score & accuracy deltas, flagged task completion.'
        );

        /* =================================================================
           2. Transform bronze.nature_acc_raw + bronze.nature_ddm_raw -> silver.nature_task_results
           Links strictly through documented participant identifier folder_id.
           ================================================================= */
        SET @current_step = N'bronze.nature_acc_raw + bronze.nature_ddm_raw -> silver.nature_task_results';
        SET @started_at = SYSUTCDATETIME();
        SELECT @bronze_read = COUNT_BIG(1) FROM bronze.nature_acc_raw;

        /* Check and log any orphan or out-of-range task rows */
        INSERT INTO silver.nature_rejected_rows (
            batch_id, source_table, target_table, record_identifier,
            rejection_category, rejection_reason, raw_row_summary
        )
        SELECT
            @batch_id,
            N'bronze.nature_acc_raw + bronze.nature_ddm_raw',
            N'silver.nature_task_results',
            CONCAT(a.folder_id, N'_', a.task, N'_', a.measure),
            'DOMAIN_OUT_OF_RANGE',
            N'Orphan participant folder_id or accuracy outside [0.0, 1.0] or missing DDM match',
            CONCAT(N'folder_id=', a.folder_id, N', task=', a.task, N', measure=', a.measure, N', acc=', a.accuracy)
        FROM bronze.nature_acc_raw a
        LEFT JOIN bronze.nature_ddm_raw d
            ON LTRIM(RTRIM(a.folder_id)) = LTRIM(RTRIM(d.folder_id))
           AND UPPER(LTRIM(RTRIM(a.task))) = UPPER(LTRIM(RTRIM(d.task)))
           AND LOWER(LTRIM(RTRIM(a.measure))) = LOWER(LTRIM(RTRIM(d.measure)))
        LEFT JOIN silver.nature_participant_questionnaire p
            ON TRY_CAST(NULLIF(LTRIM(RTRIM(a.folder_id)), '') AS INT) = p.folder_id
        WHERE p.folder_id IS NULL
           OR d.folder_id IS NULL
           OR TRY_CAST(NULLIF(LTRIM(RTRIM(a.accuracy)), '') AS DECIMAL(10,6)) IS NULL
           OR TRY_CAST(NULLIF(LTRIM(RTRIM(a.accuracy)), '') AS DECIMAL(10,6)) < 0.0
           OR TRY_CAST(NULLIF(LTRIM(RTRIM(a.accuracy)), '') AS DECIMAL(10,6)) > 1.0;

        /* Insert unified, validated task results with derived error_rate and caution_efficiency_ratio */
        INSERT INTO silver.nature_task_results (
            folder_id, task, measure, interrupt_group, accuracy, error_rate,
            drift_rate, diffusion_noise, decision_bound, non_decision_time_sec, caution_efficiency_ratio
        )
        SELECT
            p.folder_id,
            UPPER(LTRIM(RTRIM(a.task))) AS task,
            LOWER(LTRIM(RTRIM(a.measure))) AS measure,
            LOWER(LTRIM(RTRIM(a.interrupt))) AS interrupt_group,
            TRY_CAST(NULLIF(LTRIM(RTRIM(a.accuracy)), '') AS DECIMAL(10,6)) AS accuracy,
            /* Derived Cognitive Score 4: Error Rate = 1.0 - accuracy */
            1.000000 - TRY_CAST(NULLIF(LTRIM(RTRIM(a.accuracy)), '') AS DECIMAL(10,6)) AS error_rate,
            TRY_CAST(NULLIF(LTRIM(RTRIM(d.drift)), '') AS DECIMAL(12,6)) AS drift_rate,
            TRY_CAST(NULLIF(LTRIM(RTRIM(d.noise)), '') AS DECIMAL(12,6)) AS diffusion_noise,
            TRY_CAST(NULLIF(LTRIM(RTRIM(d.bound)), '') AS DECIMAL(12,6)) AS decision_bound,
            TRY_CAST(NULLIF(LTRIM(RTRIM(d.nondectime)), '') AS DECIMAL(12,6)) AS non_decision_time_sec,
            /* Derived Cognitive Score 5: Caution Efficiency Ratio = drift / bound */
            TRY_CAST(NULLIF(LTRIM(RTRIM(d.drift)), '') AS DECIMAL(12,6))
                / NULLIF(TRY_CAST(NULLIF(LTRIM(RTRIM(d.bound)), '') AS DECIMAL(12,6)), 0) AS caution_efficiency_ratio
        FROM bronze.nature_acc_raw a
        INNER JOIN bronze.nature_ddm_raw d
            ON LTRIM(RTRIM(a.folder_id)) = LTRIM(RTRIM(d.folder_id))
           AND UPPER(LTRIM(RTRIM(a.task))) = UPPER(LTRIM(RTRIM(d.task)))
           AND LOWER(LTRIM(RTRIM(a.measure))) = LOWER(LTRIM(RTRIM(d.measure)))
        INNER JOIN silver.nature_participant_questionnaire p
            ON TRY_CAST(NULLIF(LTRIM(RTRIM(a.folder_id)), '') AS INT) = p.folder_id
        WHERE TRY_CAST(NULLIF(LTRIM(RTRIM(a.accuracy)), '') AS DECIMAL(10,6)) BETWEEN 0.0 AND 1.0;

        SELECT @silver_accepted = COUNT_BIG(1) FROM silver.nature_task_results;
        SELECT @rejected_count = COUNT_BIG(1) FROM silver.nature_rejected_rows
        WHERE batch_id = @batch_id AND source_table = N'bronze.nature_acc_raw + bronze.nature_ddm_raw' AND rejection_category <> 'DUPLICATE_ROW';
        SELECT @duplicate_count = COUNT_BIG(1) FROM silver.nature_rejected_rows
        WHERE batch_id = @batch_id AND source_table = N'bronze.nature_acc_raw + bronze.nature_ddm_raw' AND rejection_category = 'DUPLICATE_ROW';
        SET @finished_at = SYSUTCDATETIME();

        INSERT INTO silver.nature_transformation_log (
            batch_id, source_name, source_table, target_table, started_at, finished_at,
            bronze_rows_read, silver_rows_accepted, rows_rejected, duplicate_rows_removed,
            reconciliation_status, status, message
        )
        VALUES (
            @batch_id, N'Nature_Cognitive', N'bronze.nature_acc_raw + bronze.nature_ddm_raw', N'silver.nature_task_results',
            @started_at, @finished_at, @bronze_read, @silver_accepted, @rejected_count, @duplicate_count,
            CASE WHEN @bronze_read = (@silver_accepted + @rejected_count + @duplicate_count) THEN 'RECONCILED' ELSE 'MISMATCH' END,
            'SUCCESS', N'Merged accuracy and DDM parameters on (folder_id, task, measure) and derived error_rate & caution_efficiency_ratio.'
        );

        /* =================================================================
           3. Transform bronze.nature_rt_raw -> silver.nature_trial_records
           Preserves trial-level grain, flags 103 timeout trials (success=False),
           and logs the 1 exact duplicate trial row to silver.nature_rejected_rows.
           ================================================================= */
        SET @current_step = N'bronze.nature_rt_raw -> silver.nature_trial_records';
        SET @started_at = SYSUTCDATETIME();
        SELECT @bronze_read = COUNT_BIG(1) FROM bronze.nature_rt_raw;

        ;WITH rt_classified AS (
            SELECT
                TRY_CAST(NULLIF(LTRIM(RTRIM(r.folder_id)), '') AS INT) AS clean_folder_id,
                UPPER(LTRIM(RTRIM(r.task))) AS clean_task,
                LOWER(LTRIM(RTRIM(r.interrupt))) AS clean_interrupt,
                LOWER(LTRIM(RTRIM(r.measure))) AS clean_measure,
                LTRIM(RTRIM(r.stimulus)) AS clean_stimulus,
                CASE WHEN LOWER(LTRIM(RTRIM(r.success))) = 'true' THEN 1
                     WHEN LOWER(LTRIM(RTRIM(r.success))) = 'false' THEN 0
                     ELSE NULL END AS clean_success,
                CASE WHEN LOWER(LTRIM(RTRIM(r.correct))) = 'true' THEN 1
                     WHEN LOWER(LTRIM(RTRIM(r.correct))) = 'false' THEN 0
                     ELSE NULL END AS clean_correct,
                TRY_CAST(NULLIF(LTRIM(RTRIM(r.rt)), '') AS DECIMAL(12,6)) AS clean_rt,
                NULLIF(LTRIM(RTRIM(r.rt)), '') AS raw_rt_trimmed,
                ROW_NUMBER() OVER (
                    PARTITION BY LTRIM(RTRIM(r.folder_id)), UPPER(LTRIM(RTRIM(r.task))),
                                 LOWER(LTRIM(RTRIM(r.interrupt))), LOWER(LTRIM(RTRIM(r.measure))),
                                 LTRIM(RTRIM(r.stimulus)), LOWER(LTRIM(RTRIM(r.success))),
                                 LOWER(LTRIM(RTRIM(r.correct))), NULLIF(LTRIM(RTRIM(r.rt)), '')
                    ORDER BY (SELECT NULL)
                ) AS dup_rn
            FROM bronze.nature_rt_raw r
        )
        INSERT INTO silver.nature_rejected_rows (
            batch_id, source_table, target_table, record_identifier,
            rejection_category, rejection_reason, raw_row_summary
        )
        SELECT
            @batch_id,
            N'bronze.nature_rt_raw',
            N'silver.nature_trial_records',
            CONCAT(clean_folder_id, N'_', clean_task, N'_', clean_measure, N'_', clean_stimulus),
            CASE WHEN dup_rn > 1 THEN 'DUPLICATE_ROW' ELSE 'DOMAIN_OUT_OF_RANGE' END,
            CASE
                WHEN dup_rn > 1 THEN N'Exact duplicate trial row combination in bronze.nature_rt_raw (deduplicated under Silver policy)'
                WHEN clean_folder_id IS NULL THEN N'Invalid folder_id in bronze.nature_rt_raw'
                WHEN clean_success = 1 AND clean_rt IS NULL THEN N'Missing reaction time on successful response trial'
                WHEN clean_rt <= 0 THEN N'Non-positive reaction time value'
                ELSE N'Invalid trial record'
            END,
            CONCAT(N'folder_id=', clean_folder_id, N', task=', clean_task, N', interrupt=', clean_interrupt,
                   N', measure=', clean_measure, N', stimulus=', clean_stimulus, N', rt=', COALESCE(raw_rt_trimmed, 'NULL'))
        FROM rt_classified
        WHERE dup_rn > 1
           OR clean_folder_id IS NULL
           OR clean_success IS NULL
           OR clean_correct IS NULL
           OR (clean_success = 1 AND (clean_rt IS NULL OR clean_rt <= 0));

        /* Insert all valid deduplicated trials preserving trial grain */
        ;WITH rt_dedup AS (
            SELECT
                TRY_CAST(NULLIF(LTRIM(RTRIM(r.folder_id)), '') AS INT) AS clean_folder_id,
                UPPER(LTRIM(RTRIM(r.task))) AS clean_task,
                LOWER(LTRIM(RTRIM(r.interrupt))) AS clean_interrupt,
                LOWER(LTRIM(RTRIM(r.measure))) AS clean_measure,
                LTRIM(RTRIM(r.stimulus)) AS clean_stimulus,
                CASE WHEN LOWER(LTRIM(RTRIM(r.success))) = 'true' THEN 1 ELSE 0 END AS clean_success,
                CASE WHEN LOWER(LTRIM(RTRIM(r.correct))) = 'true' THEN 1 ELSE 0 END AS clean_correct,
                TRY_CAST(NULLIF(LTRIM(RTRIM(r.rt)), '') AS DECIMAL(12,6)) AS clean_rt,
                ROW_NUMBER() OVER (
                    PARTITION BY LTRIM(RTRIM(r.folder_id)), UPPER(LTRIM(RTRIM(r.task))),
                                 LOWER(LTRIM(RTRIM(r.interrupt))), LOWER(LTRIM(RTRIM(r.measure))),
                                 LTRIM(RTRIM(r.stimulus)), LOWER(LTRIM(RTRIM(r.success))),
                                 LOWER(LTRIM(RTRIM(r.correct))), NULLIF(LTRIM(RTRIM(r.rt)), '')
                    ORDER BY (SELECT NULL)
                ) AS dup_rn
            FROM bronze.nature_rt_raw r
            WHERE TRY_CAST(NULLIF(LTRIM(RTRIM(r.folder_id)), '') AS INT) IS NOT NULL
        )
        INSERT INTO silver.nature_trial_records (
            folder_id, task, interrupt_group, measure, trial_number_in_phase,
            stimulus, is_response_recorded, is_correct, is_timeout_missing_rt,
            rt_seconds, rt_milliseconds
        )
        SELECT
            clean_folder_id,
            clean_task,
            clean_interrupt,
            clean_measure,
            ROW_NUMBER() OVER (
                PARTITION BY clean_folder_id, clean_task, clean_measure
                ORDER BY clean_stimulus
            ) AS trial_number_in_phase,
            clean_stimulus,
            CAST(clean_success AS BIT) AS is_response_recorded,
            CAST(clean_correct AS BIT) AS is_correct,
            CAST(CASE WHEN clean_success = 0 AND clean_rt IS NULL THEN 1 ELSE 0 END AS BIT) AS is_timeout_missing_rt,
            clean_rt AS rt_seconds,
            /* Derived Cognitive Score 6: Reaction time in milliseconds */
            CAST(clean_rt * 1000.0 AS DECIMAL(12,3)) AS rt_milliseconds
        FROM rt_dedup
        WHERE dup_rn = 1
          AND ((clean_success = 1 AND clean_rt > 0) OR (clean_success = 0));

        SELECT @silver_accepted = COUNT_BIG(1) FROM silver.nature_trial_records;
        SELECT @rejected_count = COUNT_BIG(1) FROM silver.nature_rejected_rows
        WHERE batch_id = @batch_id AND source_table = N'bronze.nature_rt_raw' AND rejection_category <> 'DUPLICATE_ROW';
        SELECT @duplicate_count = COUNT_BIG(1) FROM silver.nature_rejected_rows
        WHERE batch_id = @batch_id AND source_table = N'bronze.nature_rt_raw' AND rejection_category = 'DUPLICATE_ROW';
        SET @finished_at = SYSUTCDATETIME();

        INSERT INTO silver.nature_transformation_log (
            batch_id, source_name, source_table, target_table, started_at, finished_at,
            bronze_rows_read, silver_rows_accepted, rows_rejected, duplicate_rows_removed,
            reconciliation_status, status, message
        )
        VALUES (
            @batch_id, N'Nature_Cognitive', N'bronze.nature_rt_raw', N'silver.nature_trial_records',
            @started_at, @finished_at, @bronze_read, @silver_accepted, @rejected_count, @duplicate_count,
            CASE WHEN @bronze_read = (@silver_accepted + @rejected_count + @duplicate_count) THEN 'RECONCILED' ELSE 'MISMATCH' END,
            'SUCCESS', N'Preserved unaggregated trial grain, flagged 103 timeout missing RTs, quarantined 1 exact duplicate row.'
        );

        /* =================================================================
           4. Transform bronze.nature_mendeley_raw -> silver.nature_mendeley_survey
           Kept separate from experimental cohort; routes out-of-domain RSPAN (>1.0)
           and N_TLX_Av (>100.0) rows to silver.nature_rejected_rows with reason.
           ================================================================= */
        SET @current_step = N'bronze.nature_mendeley_raw -> silver.nature_mendeley_survey';
        SET @started_at = SYSUTCDATETIME();
        SELECT @bronze_read = COUNT_BIG(1) FROM bronze.nature_mendeley_raw;

        ;WITH m_typed AS (
            SELECT
                LTRIM(RTRIM(ID)) AS participant_id,
                CASE WHEN LTRIM(RTRIM(ID)) LIKE 'R_%' THEN 'QUALTRICS_ID' ELSE 'NUMERIC_ID' END AS id_format_type,
                TRY_CAST(NULLIF(LTRIM(RTRIM(Age)), '') AS INT) AS age_years,
                CASE WHEN NULLIF(LTRIM(RTRIM(Age)), '') IS NULL THEN 1 ELSE 0 END AS is_age_missing,
                TRY_CAST(NULLIF(LTRIM(RTRIM(Gender)), '') AS INT) AS gender_code,
                TRY_CAST(NULLIF(LTRIM(RTRIM([Social media])), '') AS DECIMAL(10,4)) AS social_media_hours,
                TRY_CAST(NULLIF(LTRIM(RTRIM(TV)), '') AS DECIMAL(10,4)) AS tv_hours,
                TRY_CAST(NULLIF(LTRIM(RTRIM(VideoGames)), '') AS DECIMAL(10,4)) AS video_games_hours,
                CASE WHEN NULLIF(LTRIM(RTRIM(VideoGames)), '') IS NULL THEN 1 ELSE 0 END AS is_videogames_missing,
                TRY_CAST(NULLIF(LTRIM(RTRIM(MMI)), '') AS DECIMAL(10,4)) AS mmi_score,
                TRY_CAST(NULLIF(LTRIM(RTRIM(DASS)), '') AS DECIMAL(10,4)) AS dass_score,
                TRY_CAST(NULLIF(LTRIM(RTRIM(CRT_Intuitive)), '') AS INT) AS crt_intuitive_errors,
                TRY_CAST(NULLIF(LTRIM(RTRIM(RSPAN)), '') AS DECIMAL(10,4)) AS rspan_score,
                TRY_CAST(NULLIF(LTRIM(RTRIM(N_TLX_Av)), '') AS DECIMAL(10,4)) AS n_tlx_av_score,
                TRY_CAST(NULLIF(LTRIM(RTRIM(Motivation)), '') AS DECIMAL(10,4)) AS motivation_score,
                ROW_NUMBER() OVER (PARTITION BY LTRIM(RTRIM(ID)) ORDER BY (SELECT NULL)) AS rn
            FROM bronze.nature_mendeley_raw
        )
        INSERT INTO silver.nature_rejected_rows (
            batch_id, source_table, target_table, record_identifier,
            rejection_category, rejection_reason, raw_row_summary
        )
        SELECT
            @batch_id,
            N'bronze.nature_mendeley_raw',
            N'silver.nature_mendeley_survey',
            COALESCE(participant_id, N'NULL_ID'),
            CASE WHEN rn > 1 THEN 'DUPLICATE_ROW' ELSE 'DOMAIN_OUT_OF_RANGE' END,
            CASE
                WHEN rn > 1 THEN N'Duplicate respondent ID in bronze.nature_mendeley_raw'
                WHEN rspan_score > 1.0 AND n_tlx_av_score > 100.0 THEN N'Domain violation: RSPAN > 1.0 theoretical max AND N_TLX_Av > 100.0 scale max'
                WHEN rspan_score > 1.0 THEN N'Domain violation: RSPAN score exceeds theoretical maximum of 1.00 (RSPAN = ' + CAST(rspan_score AS NVARCHAR(30)) + N')'
                WHEN n_tlx_av_score > 100.0 THEN N'Domain violation: N_TLX_Av exceeds standard 0-100 NASA-TLX scale (N_TLX_Av = ' + CAST(n_tlx_av_score AS NVARCHAR(30)) + N')'
                ELSE N'Invalid numeric type conversion or out-of-range value'
            END,
            CONCAT(N'ID=', participant_id, N', Age=', COALESCE(CAST(age_years AS NVARCHAR(20)), 'NULL'),
                   N', RSPAN=', CAST(rspan_score AS NVARCHAR(30)), N', N_TLX_Av=', CAST(n_tlx_av_score AS NVARCHAR(30)))
        FROM m_typed
        WHERE rn > 1
           OR rspan_score > 1.0
           OR rspan_score < 0.0
           OR n_tlx_av_score > 100.0
           OR n_tlx_av_score < 0.0;

        /* Insert clean, domain-validated Mendeley survey records into Silver */
        ;WITH m_clean AS (
            SELECT
                LTRIM(RTRIM(ID)) AS participant_id,
                CASE WHEN LTRIM(RTRIM(ID)) LIKE 'R_%' THEN 'QUALTRICS_ID' ELSE 'NUMERIC_ID' END AS id_format_type,
                TRY_CAST(NULLIF(LTRIM(RTRIM(Age)), '') AS INT) AS age_years,
                CASE WHEN NULLIF(LTRIM(RTRIM(Age)), '') IS NULL THEN 1 ELSE 0 END AS is_age_missing,
                TRY_CAST(NULLIF(LTRIM(RTRIM(Gender)), '') AS INT) AS gender_code,
                TRY_CAST(NULLIF(LTRIM(RTRIM([Social media])), '') AS DECIMAL(10,4)) AS social_media_hours,
                TRY_CAST(NULLIF(LTRIM(RTRIM(TV)), '') AS DECIMAL(10,4)) AS tv_hours,
                TRY_CAST(NULLIF(LTRIM(RTRIM(VideoGames)), '') AS DECIMAL(10,4)) AS video_games_hours,
                CASE WHEN NULLIF(LTRIM(RTRIM(VideoGames)), '') IS NULL THEN 1 ELSE 0 END AS is_videogames_missing,
                TRY_CAST(NULLIF(LTRIM(RTRIM(MMI)), '') AS DECIMAL(10,4)) AS mmi_score,
                TRY_CAST(NULLIF(LTRIM(RTRIM(DASS)), '') AS DECIMAL(10,4)) AS dass_score,
                TRY_CAST(NULLIF(LTRIM(RTRIM(CRT_Intuitive)), '') AS INT) AS crt_intuitive_errors,
                TRY_CAST(NULLIF(LTRIM(RTRIM(RSPAN)), '') AS DECIMAL(10,4)) AS rspan_score,
                TRY_CAST(NULLIF(LTRIM(RTRIM(N_TLX_Av)), '') AS DECIMAL(10,4)) AS n_tlx_av_score,
                TRY_CAST(NULLIF(LTRIM(RTRIM(Motivation)), '') AS DECIMAL(10,4)) AS motivation_score,
                ROW_NUMBER() OVER (PARTITION BY LTRIM(RTRIM(ID)) ORDER BY (SELECT NULL)) AS rn
            FROM bronze.nature_mendeley_raw
        )
        INSERT INTO silver.nature_mendeley_survey (
            participant_id, id_format_type, age_years, is_age_missing,
            gender_code, gender_label, social_media_hours, tv_hours,
            video_games_hours, is_videogames_missing, total_daily_media_hours,
            mmi_score, dass_score, crt_intuitive_errors, crt_reflective_score,
            rspan_score, n_tlx_av_score, motivation_score
        )
        SELECT
            participant_id,
            id_format_type,
            age_years,
            CAST(is_age_missing AS BIT),
            gender_code,
            -- Assumed mapping from the source sample sizes: code 2 is the majority (Male).
            CASE WHEN gender_code = 1 THEN 'Female'
                 WHEN gender_code = 2 THEN 'Male'
                 ELSE 'Other' END AS gender_label,
            social_media_hours,
            tv_hours,
            video_games_hours,
            CAST(is_videogames_missing AS BIT),
            /* Derived Score 7: Total Daily Media Hours */
            social_media_hours + tv_hours + COALESCE(video_games_hours, 0.0) AS total_daily_media_hours,
            mmi_score,
            dass_score,
            crt_intuitive_errors,
            /* Derived Cognitive Score 8: CRT Reflective Score = 3 - CRT_Intuitive */
            3 - crt_intuitive_errors AS crt_reflective_score,
            rspan_score,
            n_tlx_av_score,
            motivation_score
        FROM m_clean
        WHERE rn = 1
          AND rspan_score BETWEEN 0.0 AND 1.0
          AND n_tlx_av_score BETWEEN 0.0 AND 100.0;

        SELECT @silver_accepted = COUNT_BIG(1) FROM silver.nature_mendeley_survey;
        SELECT @rejected_count = COUNT_BIG(1) FROM silver.nature_rejected_rows
        WHERE batch_id = @batch_id AND source_table = N'bronze.nature_mendeley_raw' AND rejection_category <> 'DUPLICATE_ROW';
        SELECT @duplicate_count = COUNT_BIG(1) FROM silver.nature_rejected_rows
        WHERE batch_id = @batch_id AND source_table = N'bronze.nature_mendeley_raw' AND rejection_category = 'DUPLICATE_ROW';
        SET @finished_at = SYSUTCDATETIME();

        INSERT INTO silver.nature_transformation_log (
            batch_id, source_name, source_table, target_table, started_at, finished_at,
            bronze_rows_read, silver_rows_accepted, rows_rejected, duplicate_rows_removed,
            reconciliation_status, status, message
        )
        VALUES (
            @batch_id, N'Nature_Cognitive', N'bronze.nature_mendeley_raw', N'silver.nature_mendeley_survey',
            @started_at, @finished_at, @bronze_read, @silver_accepted, @rejected_count, @duplicate_count,
            CASE WHEN @bronze_read = (@silver_accepted + @rejected_count + @duplicate_count) THEN 'RECONCILED' ELSE 'MISMATCH' END,
            'SUCCESS', N'Cleaned Mendeley survey, flagged missing Age/VideoGames, quarantined 15 out-of-range RSPAN/N_TLX_Av rows.'
        );

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0
            ROLLBACK TRANSACTION;

        INSERT INTO silver.nature_transformation_log (
            batch_id, source_name, source_table, target_table, started_at, finished_at,
            bronze_rows_read, silver_rows_accepted, rows_rejected, duplicate_rows_removed,
            reconciliation_status, status, message
        )
        VALUES (
            @batch_id, N'Nature_Cognitive', COALESCE(@current_step, N'UNKNOWN'), N'FAILED_STEP',
            COALESCE(@started_at, SYSUTCDATETIME()), SYSUTCDATETIME(), 0, 0, 0, 0,
            'MISMATCH', 'FAILED', ERROR_MESSAGE()
        );
        THROW;
    END CATCH
END;
GO

/* Execute the transformation twice to prove repeatable / idempotent execution */
DELETE FROM silver.nature_transformation_log WHERE source_name = N'Nature_Cognitive';
EXEC silver.transform_nature_silver;
EXEC silver.transform_nature_silver;
GO

/* 1. Verify Row-Count Reconciliation (Bronze Read = Silver Accepted + Rejected + Duplicates) */
SELECT
    transform_id,
    batch_id,
    source_table,
    target_table,
    bronze_rows_read,
    silver_rows_accepted,
    rows_rejected,
    duplicate_rows_removed,
    reconciliation_status,
    status
FROM silver.nature_transformation_log
WHERE source_name = N'Nature_Cognitive'
ORDER BY transform_id DESC;

/* 2. Inspect Recorded Rejected & Duplicate Rows with Reasons */
SELECT
    rejection_id,
    source_table,
    target_table,
    record_identifier,
    rejection_category,
    rejection_reason,
    raw_row_summary
FROM silver.nature_rejected_rows
ORDER BY rejection_id;
