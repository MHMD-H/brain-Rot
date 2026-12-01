USE [main-db];
GO

CREATE OR ALTER PROCEDURE gold.build_nature_gold
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @batch_id     UNIQUEIDENTIFIER = NEWID(),
            @started_at   DATETIME2(3),
            @finished_at  DATETIME2(3),
            @rows_loaded  BIGINT,
            @current_step NVARCHAR(128);

    BEGIN TRY
        BEGIN TRANSACTION;

        DELETE FROM gold.fact_nature_mendeley_cognition;
        DELETE FROM gold.fact_nature_task_performance;
        DELETE FROM gold.dim_nature_mendeley_respondent;
        DELETE FROM gold.dim_nature_task_phase;
        DELETE FROM gold.dim_nature_participant;

        SET @current_step = N'gold.dim_nature_participant';
        SET @started_at = SYSUTCDATETIME();

        ;WITH p_tiered AS (
            SELECT
                folder_id,
                interrupt_group,
                suq_score,
                NTILE(3) OVER (ORDER BY suq_score, folder_id) AS suq_ntile,
                bsmars_score,
                NTILE(3) OVER (ORDER BY bsmars_score, folder_id) AS bsmars_ntile,
                meta_cc_score,
                meta_pos_score,
                meta_csc_score,
                meta_neg_score,
                meta_nc_score,
                meta_total_score,
                engage_score,
                completed_ld_task,
                completed_pm_task,
                tasks_completed_count,
                completion_status
            FROM silver.nature_participant_questionnaire
        )
        INSERT INTO gold.dim_nature_participant (
            folder_id, interrupt_group, suq_score, suq_usage_tier,
            bsmars_score, bsmars_risk_tier, meta_cc_score, meta_pos_score,
            meta_csc_score, meta_neg_score, meta_nc_score, meta_total_score,
            engage_score, completed_ld_task, completed_pm_task,
            tasks_completed_count, completion_status
        )
        SELECT
            folder_id,
            interrupt_group,
            suq_score,
            CASE suq_ntile WHEN 1 THEN 'Low' WHEN 2 THEN 'Moderate' ELSE 'High' END,
            bsmars_score,
            CASE bsmars_ntile WHEN 1 THEN 'Low' WHEN 2 THEN 'Moderate' ELSE 'High' END,
            meta_cc_score,
            meta_pos_score,
            meta_csc_score,
            meta_neg_score,
            meta_nc_score,
            meta_total_score,
            engage_score,
            completed_ld_task,
            completed_pm_task,
            tasks_completed_count,
            completion_status
        FROM p_tiered
        ORDER BY folder_id;

        SET @rows_loaded = @@ROWCOUNT;
        SET @finished_at = SYSUTCDATETIME();
        INSERT INTO gold.nature_build_log (batch_id, source_name, target_table, table_role, started_at, finished_at, rows_loaded, status, message)
        VALUES (@batch_id, N'Nature_Cognitive', @current_step, 'DIMENSION', @started_at, @finished_at, @rows_loaded, 'SUCCESS', N'Built experimental participant dimension with SUQ and BSMARS tiers.');

        SET @current_step = N'gold.dim_nature_task_phase';
        SET @started_at = SYSUTCDATETIME();

        ;WITH distinct_phases AS (
            SELECT DISTINCT task AS task_code, measure AS measure_phase FROM silver.nature_trial_records
            UNION
            SELECT DISTINCT task AS task_code, measure AS measure_phase FROM silver.nature_task_results
        )
        INSERT INTO gold.dim_nature_task_phase (
            task_code, task_name, measure_phase, phase_order, is_evaluated_ddm_phase
        )
        SELECT
            task_code,
            CASE WHEN task_code = 'LD' THEN 'Lexical Decision'
                 WHEN task_code = 'PM' THEN 'Prospective Memory'
                 ELSE task_code END,
            measure_phase,
            CASE measure_phase WHEN 'train' THEN 1 WHEN 'pre' THEN 2 WHEN 'post' THEN 3 ELSE 4 END,
            CAST(CASE WHEN measure_phase IN ('pre', 'post') THEN 1 ELSE 0 END AS BIT)
        FROM distinct_phases
        ORDER BY task_code,
                 CASE measure_phase WHEN 'train' THEN 1 WHEN 'pre' THEN 2 WHEN 'post' THEN 3 ELSE 4 END;

        SET @rows_loaded = @@ROWCOUNT;
        SET @finished_at = SYSUTCDATETIME();
        INSERT INTO gold.nature_build_log (batch_id, source_name, target_table, table_role, started_at, finished_at, rows_loaded, status, message)
        VALUES (@batch_id, N'Nature_Cognitive', @current_step, 'DIMENSION', @started_at, @finished_at, @rows_loaded, 'SUCCESS', N'Built task and measurement phase dimension.');

        SET @current_step = N'gold.dim_nature_mendeley_respondent';
        SET @started_at = SYSUTCDATETIME();

        ;WITH m_tiered AS (
            SELECT
                participant_id,
                id_format_type,
                age_years,
                is_age_missing,
                gender_code,
                gender_label,
                NTILE(3) OVER (ORDER BY mmi_score, participant_id) AS mmi_ntile
            FROM silver.nature_mendeley_survey
        )
        INSERT INTO gold.dim_nature_mendeley_respondent (
            participant_id, id_format_type, age_years, age_group,
            is_age_missing, gender_code, gender_label, mmi_tier
        )
        SELECT
            participant_id,
            id_format_type,
            age_years,
            CASE
                WHEN age_years IS NULL THEN 'Unknown'
                WHEN age_years < 25 THEN '18-24'
                WHEN age_years BETWEEN 25 AND 34 THEN '25-34'
                ELSE '35+'
            END,
            is_age_missing,
            gender_code,
            gender_label,
            CASE mmi_ntile WHEN 1 THEN 'Low_MMI' WHEN 2 THEN 'Moderate_MMI' ELSE 'High_MMI' END
        FROM m_tiered
        ORDER BY participant_id;

        SET @rows_loaded = @@ROWCOUNT;
        SET @finished_at = SYSUTCDATETIME();
        INSERT INTO gold.nature_build_log (batch_id, source_name, target_table, table_role, started_at, finished_at, rows_loaded, status, message)
        VALUES (@batch_id, N'Nature_Cognitive', @current_step, 'DIMENSION', @started_at, @finished_at, @rows_loaded, 'SUCCESS', N'Built Mendeley respondent dimension with age groups and MMI tiers.');

        SET @current_step = N'gold.fact_nature_task_performance';
        SET @started_at = SYSUTCDATETIME();

        ;WITH trial_agg AS (
            SELECT
                folder_id,
                task,
                measure,
                COUNT(1) AS total_trials_count,
                SUM(CASE WHEN is_response_recorded = 1 THEN 1 ELSE 0 END) AS responded_trials_count,
                SUM(CASE WHEN is_timeout_missing_rt = 1 THEN 1 ELSE 0 END) AS timeout_trials_count,
                SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) AS correct_trials_count,
                CAST(AVG(CASE WHEN is_response_recorded = 1 THEN rt_seconds END) AS DECIMAL(12,6)) AS mean_rt_seconds,
                CAST(AVG(CASE WHEN is_response_recorded = 1 THEN rt_milliseconds END) AS DECIMAL(12,3)) AS mean_rt_milliseconds,
                CAST(STDEV(CASE WHEN is_response_recorded = 1 THEN rt_seconds END) AS DECIMAL(12,6)) AS sd_rt_seconds
            FROM silver.nature_trial_records
            GROUP BY folder_id, task, measure
        )
        INSERT INTO gold.fact_nature_task_performance (
            participant_sk, task_phase_sk, folder_id, interrupt_group,
            accuracy, error_rate, drift_rate, diffusion_noise,
            decision_bound, non_decision_time_sec, caution_efficiency_ratio,
            total_trials_count, responded_trials_count, timeout_trials_count,
            correct_trials_count, mean_rt_seconds, mean_rt_milliseconds, sd_rt_seconds
        )
        SELECT
            dp.participant_sk,
            dtp.task_phase_sk,
            tr.folder_id,
            tr.interrupt_group,
            tr.accuracy,
            tr.error_rate,
            tr.drift_rate,
            tr.diffusion_noise,
            tr.decision_bound,
            tr.non_decision_time_sec,
            tr.caution_efficiency_ratio,
            COALESCE(ta.total_trials_count, 0),
            COALESCE(ta.responded_trials_count, 0),
            COALESCE(ta.timeout_trials_count, 0),
            COALESCE(ta.correct_trials_count, 0),
            ta.mean_rt_seconds,
            ta.mean_rt_milliseconds,
            ta.sd_rt_seconds
        FROM silver.nature_task_results tr
        INNER JOIN gold.dim_nature_participant dp
            ON tr.folder_id = dp.folder_id
        INNER JOIN gold.dim_nature_task_phase dtp
            ON tr.task = dtp.task_code AND tr.measure = dtp.measure_phase
        LEFT JOIN trial_agg ta
            ON tr.folder_id = ta.folder_id AND tr.task = ta.task AND tr.measure = ta.measure;

        SET @rows_loaded = @@ROWCOUNT;
        SET @finished_at = SYSUTCDATETIME();
        INSERT INTO gold.nature_build_log (batch_id, source_name, target_table, table_role, started_at, finished_at, rows_loaded, status, message)
        VALUES (@batch_id, N'Nature_Cognitive', @current_step, 'FACT', @started_at, @finished_at, @rows_loaded, 'SUCCESS', N'Built task performance fact table linking accuracy, DDM, and trial reaction times.');

        SET @current_step = N'gold.fact_nature_mendeley_cognition';
        SET @started_at = SYSUTCDATETIME();

        INSERT INTO gold.fact_nature_mendeley_cognition (
            respondent_sk, participant_id, social_media_hours, tv_hours,
            video_games_hours, is_videogames_missing, total_daily_media_hours,
            mmi_score, dass_score, crt_intuitive_errors, crt_reflective_score,
            rspan_score, n_tlx_av_score, motivation_score
        )
        SELECT
            dmr.respondent_sk,
            ms.participant_id,
            ms.social_media_hours,
            ms.tv_hours,
            ms.video_games_hours,
            ms.is_videogames_missing,
            ms.total_daily_media_hours,
            ms.mmi_score,
            ms.dass_score,
            ms.crt_intuitive_errors,
            ms.crt_reflective_score,
            ms.rspan_score,
            ms.n_tlx_av_score,
            ms.motivation_score
        FROM silver.nature_mendeley_survey ms
        INNER JOIN gold.dim_nature_mendeley_respondent dmr
            ON ms.participant_id = dmr.participant_id;

        SET @rows_loaded = @@ROWCOUNT;
        SET @finished_at = SYSUTCDATETIME();
        INSERT INTO gold.nature_build_log (batch_id, source_name, target_table, table_role, started_at, finished_at, rows_loaded, status, message)
        VALUES (@batch_id, N'Nature_Cognitive', @current_step, 'FACT', @started_at, @finished_at, @rows_loaded, 'SUCCESS', N'Built Mendeley cognition and media consumption fact table.');

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0
            ROLLBACK TRANSACTION;

        INSERT INTO gold.nature_build_log (batch_id, source_name, target_table, table_role, started_at, finished_at, rows_loaded, status, message)
        VALUES (@batch_id, N'Nature_Cognitive', COALESCE(@current_step, N'UNKNOWN'), 'FAILED', COALESCE(@started_at, SYSUTCDATETIME()), SYSUTCDATETIME(), 0, 'FAILED', ERROR_MESSAGE());
        THROW;
    END CATCH
END;
GO

DELETE FROM gold.nature_build_log WHERE source_name = N'Nature_Cognitive';
EXEC gold.build_nature_gold;
EXEC gold.build_nature_gold;
GO

SELECT build_id, batch_id, target_table, table_role, rows_loaded, status, message
FROM gold.nature_build_log
WHERE source_name = N'Nature_Cognitive'
ORDER BY build_id DESC;
