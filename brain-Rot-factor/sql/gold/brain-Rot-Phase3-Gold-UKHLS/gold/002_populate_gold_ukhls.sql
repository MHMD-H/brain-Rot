USE [main-db];
GO

-- ============================================================================
-- Script: 002_populate_gold_ukhls.sql
-- Project: Brain Rot Data Warehouse
-- Phase: 3 - Gold Layer (UKHLS Dataset)
-- Source: silver.ukhls_person_wave
-- Target: gold.loneliness_trends_mart
-- Logging: silver.ukhls_transformation_log
-- Guarantees:
--   1. Reads exclusively from silver.ukhls_person_wave (validated, cleaned data)
--   2. Maps all categorical codes to conformed dimension keys
--   3. Engineers derived features (binary flags, composite scores)
--   4. Computes income percentile for flag_low_income
--   5. Transactional & Idempotent (Safe to rerun)
--   6. Full reconciliation between Silver source and Gold output
-- ============================================================================

IF OBJECT_ID(N'silver.ukhls_transformation_log', N'U') IS NULL
BEGIN
    CREATE TABLE silver.ukhls_transformation_log (
        transformation_id BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        batch_id UNIQUEIDENTIFIER NOT NULL,
        source_name NVARCHAR(200) NOT NULL,
        source_table NVARCHAR(257) NULL,
        target_table NVARCHAR(257) NOT NULL,
        started_at DATETIME2(3) NOT NULL,
        finished_at DATETIME2(3) NULL,
        rows_read BIGINT NULL,
        rows_written BIGINT NULL,
        rows_rejected BIGINT NULL,
        status VARCHAR(20) NOT NULL,
        message NVARCHAR(2000) NULL,
        CONSTRAINT CK_ukhls_transformation_log_rows_read CHECK (rows_read IS NULL OR rows_read >= 0),
        CONSTRAINT CK_ukhls_transformation_log_rows_written CHECK (rows_written IS NULL OR rows_written >= 0),
        CONSTRAINT CK_ukhls_transformation_log_rows_rejected CHECK (rows_rejected IS NULL OR rows_rejected >= 0),
        CONSTRAINT CK_ukhls_transformation_log_time CHECK (finished_at IS NULL OR finished_at >= started_at),
        CONSTRAINT CK_ukhls_transformation_log_status CHECK (status IN ('RUNNING', 'SUCCESS', 'FAILED'))
    );
END;
GO

SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @batch_id UNIQUEIDENTIFIER = NEWID();
DECLARE @source_name NVARCHAR(200) = N'Understanding Society (UKHLS) Wave 15';
DECLARE @source_table NVARCHAR(257) = N'silver.ukhls_person_wave';
DECLARE @target_table NVARCHAR(257) = N'gold.loneliness_trends_mart';
DECLARE @transformation_id BIGINT;
DECLARE @started_at DATETIME2(3) = SYSUTCDATETIME();

-- Register transformation execution
INSERT INTO silver.ukhls_transformation_log
(batch_id, source_name, source_table, target_table, started_at, status, message)
VALUES
(@batch_id, @source_name, @source_table, @target_table, @started_at, 'RUNNING',
 N'Starting Gold mart population from silver.ukhls_person_wave.');
SET @transformation_id = SCOPE_IDENTITY();

BEGIN TRY
    BEGIN TRANSACTION;

    -- ========================================================================
    -- 1. Idempotency: Clear existing Wave 15 Gold data
    -- ========================================================================
    DELETE FROM gold.loneliness_trends_mart WHERE wave_number = 15;

    -- ========================================================================
    -- 2. Pre-compute income 25th percentile for flag_low_income
    -- ========================================================================
    DECLARE @income_p25 DECIMAL(18,4);
    SELECT @income_p25 = DISTINCT_VALUE
    FROM (
        SELECT net_monthly_income AS DISTINCT_VALUE,
               PERCENT_RANK() OVER (ORDER BY net_monthly_income) AS pct_rank
        FROM silver.ukhls_person_wave
        WHERE net_monthly_income IS NOT NULL AND net_monthly_income >= 0
    ) t
    WHERE pct_rank >= 0.25
    ORDER BY DISTINCT_VALUE
    OFFSET 0 ROWS FETCH NEXT 1 ROW ONLY;

    IF @income_p25 IS NULL SET @income_p25 = 0;

    -- ========================================================================
    -- 3. Populate Gold Mart with dimension key lookups & feature engineering
    -- ========================================================================
    INSERT INTO gold.loneliness_trends_mart
    (
        pidp, wave_number,
        sex_key, age_group_key, region_key, marital_key, ethnicity_key,
        qualification_key, employment_key, health_key, loneliness_key,
        isolation_key, ghq_severity_key,
        age, birth_year, net_monthly_income, num_children, is_urban, is_full_time_job,
        general_health_score, ghq_likert_score, ghq_caseness_score,
        sf12_physical, sf12_mental,
        ghq_concentration, ghq_sleep_loss, ghq_playing_useful_role, ghq_capable_decisions,
        ghq_constantly_strained, ghq_overcome_difficulties, ghq_enjoy_activities,
        ghq_face_up_problems, ghq_unhappy_depressed, ghq_losing_confidence,
        ghq_worthless, ghq_reasonably_happy,
        loneliness_score, loneliness_label, isolation_score, isolation_label,
        life_sat_health, life_sat_income, life_sat_housing, life_sat_leisure,
        life_sat_overall, life_sat_mean,
        social_with_kids, net_use_code,
        weight_individual_lw, weight_self_completion_lw, weight_cross_sectional_xw,
        flag_lonely, flag_isolated, flag_distressed, flag_poor_health,
        flag_low_income, flag_young_adult, flag_elderly,
        flag_lives_alone_proxy, flag_economically_inactive,
        _batch_id, _source_table, _created_at
    )
    SELECT
        s.pidp,
        s.wave_number,

        -- ===== Dimension Key Lookups =====
        -- Sex
        ISNULL(s.sex, 0) AS sex_key,

        -- Age Group (mapped to analytical bands)
        CASE
            WHEN s.age_dv BETWEEN 16 AND 24 THEN 1
            WHEN s.age_dv BETWEEN 25 AND 34 THEN 2
            WHEN s.age_dv BETWEEN 35 AND 44 THEN 3
            WHEN s.age_dv BETWEEN 45 AND 54 THEN 4
            WHEN s.age_dv BETWEEN 55 AND 64 THEN 5
            WHEN s.age_dv BETWEEN 65 AND 74 THEN 6
            WHEN s.age_dv >= 75 THEN 7
            ELSE 1 -- Default: youngest band for NULL ages
        END AS age_group_key,

        -- Region
        ISNULL(s.government_office_region, 0) AS region_key,

        -- Marital Status
        ISNULL(s.marital_status, 0) AS marital_key,

        -- Ethnicity
        CASE
            WHEN s.ethnicity IS NULL THEN 0
            WHEN s.ethnicity IN (1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,97) THEN s.ethnicity
            ELSE 0
        END AS ethnicity_key,

        -- Qualification
        CASE
            WHEN s.highest_qualification IS NULL THEN 0
            WHEN s.highest_qualification IN (1,2,3,4,5,9) THEN s.highest_qualification
            ELSE 0
        END AS qualification_key,

        -- Employment
        CASE
            WHEN s.employment_status IS NULL THEN 0
            WHEN s.employment_status IN (1,2,3,4,5,6,7,8,9,10,11,12,13,15,97) THEN s.employment_status
            ELSE 0
        END AS employment_key,

        -- General Health
        CASE
            WHEN s.general_health IS NULL THEN 0
            WHEN s.general_health BETWEEN 1 AND 5 THEN s.general_health
            ELSE 0
        END AS health_key,

        -- Loneliness
        ISNULL(s.loneliness, 0) AS loneliness_key,

        -- Isolation
        ISNULL(s.social_isolation, 0) AS isolation_key,

        -- GHQ Severity Band
        CASE
            WHEN s.ghq_score_caseness IS NULL THEN 0
            WHEN s.ghq_score_caseness = 0 THEN 1
            WHEN s.ghq_score_caseness BETWEEN 1 AND 3 THEN 2
            WHEN s.ghq_score_caseness BETWEEN 4 AND 6 THEN 3
            WHEN s.ghq_score_caseness BETWEEN 7 AND 12 THEN 4
            ELSE 0
        END AS ghq_severity_key,

        -- ===== Core Measures =====
        s.age_dv AS age,
        s.birth_year,
        s.net_monthly_income,
        s.num_children,
        CASE WHEN s.urban_rural = 1 THEN 1 WHEN s.urban_rural = 2 THEN 0 ELSE NULL END AS is_urban,
        CASE WHEN s.job_full_time = 1 THEN 1 WHEN s.job_full_time = 2 THEN 0 ELSE NULL END AS is_full_time_job,

        -- ===== Mental Health Measures =====
        s.general_health AS general_health_score,
        s.ghq_score_likert AS ghq_likert_score,
        s.ghq_score_caseness AS ghq_caseness_score,
        s.sf12_physical_component AS sf12_physical,
        s.sf12_mental_component AS sf12_mental,

        -- ===== GHQ-12 Individual Items =====
        s.ghq_concentration,
        s.ghq_sleep_loss,
        s.ghq_playing_useful_role,
        s.ghq_capable_decisions,
        s.ghq_constantly_strained,
        s.ghq_overcome_difficulties,
        s.ghq_enjoy_activities,
        s.ghq_face_up_problems,
        s.ghq_unhappy_depressed,
        s.ghq_losing_confidence,
        s.ghq_worthless,
        s.ghq_reasonably_happy,

        -- ===== Loneliness & Isolation =====
        s.loneliness AS loneliness_score,
        CASE
            WHEN s.loneliness = 1 THEN 'Hardly Ever/Never'
            WHEN s.loneliness = 2 THEN 'Some of the Time'
            WHEN s.loneliness = 3 THEN 'Often'
            ELSE NULL
        END AS loneliness_label,
        s.social_isolation AS isolation_score,
        CASE
            WHEN s.social_isolation = 1 THEN 'Hardly Ever/Never'
            WHEN s.social_isolation = 2 THEN 'Some of the Time'
            WHEN s.social_isolation = 3 THEN 'Often'
            ELSE NULL
        END AS isolation_label,

        -- ===== Life Satisfaction =====
        s.life_sat_health,
        s.life_sat_income,
        s.life_sat_housing,
        s.life_sat_leisure,
        s.life_sat_overall,
        -- Engineered: Mean Life Satisfaction across available domains
        CAST(
            (ISNULL(s.life_sat_health, 0) + ISNULL(s.life_sat_income, 0)
             + ISNULL(s.life_sat_housing, 0) + ISNULL(s.life_sat_leisure, 0)
             + ISNULL(s.life_sat_overall, 0))
            * 1.0
            / NULLIF(
                CASE WHEN s.life_sat_health IS NOT NULL THEN 1 ELSE 0 END
              + CASE WHEN s.life_sat_income IS NOT NULL THEN 1 ELSE 0 END
              + CASE WHEN s.life_sat_housing IS NOT NULL THEN 1 ELSE 0 END
              + CASE WHEN s.life_sat_leisure IS NOT NULL THEN 1 ELSE 0 END
              + CASE WHEN s.life_sat_overall IS NOT NULL THEN 1 ELSE 0 END
            , 0)
        AS DECIMAL(4,2)) AS life_sat_mean,

        -- ===== Digital & Social =====
        s.social_with_kids,
        s.net_use AS net_use_code,

        -- ===== Survey Weights =====
        s.weight_indinus_lw AS weight_individual_lw,
        s.weight_indscus_lw AS weight_self_completion_lw,
        s.weight_ind5mus_xw AS weight_cross_sectional_xw,

        -- ===== Engineered Binary Flags =====
        -- flag_lonely: Experiences loneliness at least sometimes
        CASE WHEN ISNULL(s.loneliness, 0) IN (2, 3) THEN 1 ELSE 0 END AS flag_lonely,

        -- flag_isolated: Experiences social isolation at least sometimes
        CASE WHEN ISNULL(s.social_isolation, 0) IN (2, 3) THEN 1 ELSE 0 END AS flag_isolated,

        -- flag_distressed: GHQ-12 caseness threshold (>=4 indicates probable psychological distress)
        CASE WHEN ISNULL(s.ghq_score_caseness, 0) >= 4 THEN 1 ELSE 0 END AS flag_distressed,

        -- flag_poor_health: Self-reports poor or very poor health
        CASE WHEN ISNULL(s.general_health, 0) IN (4, 5) THEN 1 ELSE 0 END AS flag_poor_health,

        -- flag_low_income: Net monthly income below 25th percentile
        CASE WHEN s.net_monthly_income IS NOT NULL AND s.net_monthly_income < @income_p25 THEN 1 ELSE 0 END AS flag_low_income,

        -- flag_young_adult: Age 16-34
        CASE WHEN ISNULL(s.age_dv, 0) BETWEEN 16 AND 34 THEN 1 ELSE 0 END AS flag_young_adult,

        -- flag_elderly: Age 65+
        CASE WHEN ISNULL(s.age_dv, 0) >= 65 THEN 1 ELSE 0 END AS flag_elderly,

        -- flag_lives_alone_proxy: Single AND no children (proxy for living alone)
        CASE
            WHEN ISNULL(s.marital_status, 0) IN (1, 3, 4, 5) AND ISNULL(s.num_children, 0) = 0
            THEN 1 ELSE 0
        END AS flag_lives_alone_proxy,

        -- flag_economically_inactive: Not in employment/self-employment
        CASE
            WHEN ISNULL(s.employment_status, 0) NOT IN (1, 2) THEN 1 ELSE 0
        END AS flag_economically_inactive,

        -- ===== Lineage =====
        @batch_id,
        @source_table,
        SYSUTCDATETIME()

    FROM silver.ukhls_person_wave s
    WHERE s.wave_number = 15;

    -- ========================================================================
    -- 4. Reconciliation
    -- ========================================================================
    DECLARE @silver_rows BIGINT;
    DECLARE @gold_rows BIGINT;

    SELECT @silver_rows = COUNT_BIG(*) FROM silver.ukhls_person_wave WHERE wave_number = 15;
    SELECT @gold_rows = COUNT_BIG(*) FROM gold.loneliness_trends_mart WHERE wave_number = 15;

    IF @silver_rows <> @gold_rows
    BEGIN
        DECLARE @recon_msg NVARCHAR(500) = CONCAT(
            N'RECONCILIATION MISMATCH: Silver=', @silver_rows, N', Gold=', @gold_rows
        );
        RAISERROR(@recon_msg, 16, 1);
    END;

    COMMIT TRANSACTION;

    -- ========================================================================
    -- 5. Update transformation log with SUCCESS
    -- ========================================================================
    UPDATE silver.ukhls_transformation_log
    SET finished_at = SYSUTCDATETIME(),
        rows_read = @silver_rows,
        rows_written = @gold_rows,
        rows_rejected = 0,
        status = 'SUCCESS',
        message = CONCAT(N'Successfully populated Gold mart. Read: ', @silver_rows,
                         N', Written: ', @gold_rows,
                         N', Income P25 threshold: ', CAST(@income_p25 AS VARCHAR(20)))
    WHERE transformation_id = @transformation_id;

    PRINT '=======================================================';
    PRINT 'Gold Mart Population Completed Successfully!';
    PRINT 'Batch ID:       ' + CAST(@batch_id AS VARCHAR(40));
    PRINT 'Rows Read:      ' + CAST(@silver_rows AS VARCHAR(20));
    PRINT 'Rows Written:   ' + CAST(@gold_rows AS VARCHAR(20));
    PRINT 'Reconciliation: MATCH (100% accounted for)';
    PRINT 'Income P25:     ' + CAST(@income_p25 AS VARCHAR(20));
    PRINT '=======================================================';

END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;

    DECLARE @error_msg NVARCHAR(2000) = ERROR_MESSAGE();

    UPDATE silver.ukhls_transformation_log
    SET finished_at = SYSUTCDATETIME(),
        status = 'FAILED',
        message = @error_msg
    WHERE transformation_id = @transformation_id;

    PRINT 'Gold Mart Population Failed: ' + @error_msg;
    THROW;
END CATCH;
GO
