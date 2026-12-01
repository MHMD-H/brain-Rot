-- ============================================================================
-- Script: 002_transform_silver_ukhls.sql
-- Project: Brain Rot Data Warehouse
-- Phase: 2 - Silver Layer (UKHLS Dataset)
-- Source: bronze.uk_indresp_raw (Single-column raw lines from o_indresp.csv)
-- Target: silver.ukhls_person_wave & silver.ukhls_rejected_records
-- Logging: silver.ukhls_transformation_log
-- Guarantees:
--   1. Direct ingestion from bronze.uk_indresp_raw (No split files or partition tables needed)
--   2. Transactional & Idempotent (Safe to rerun)
--   3. Explicit rejection tracking with reason codes
--   4. Negative survey missing code elimination (-1..-9 -> NULL)
--   5. Full reconciliation between Bronze data rows and Silver accepted/rejected rows
-- ============================================================================

USE [main-db] ;
GO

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
DECLARE @source_table NVARCHAR(257) = N'bronze.uk_indresp_raw';
DECLARE @target_table NVARCHAR(257) = N'silver.ukhls_person_wave';
DECLARE @transformation_id BIGINT;
DECLARE @started_at DATETIME2(3) = SYSUTCDATETIME();

-- Register transformation execution in RUNNING state
INSERT INTO silver.ukhls_transformation_log
(
    batch_id, source_name, source_table, target_table,
    started_at, status, message
)
VALUES
(
    @batch_id, @source_name, @source_table, @target_table,
    @started_at, 'RUNNING', N'Starting transactional transformation from bronze.uk_indresp_raw to Silver.'
);
SET @transformation_id = SCOPE_IDENTITY();

BEGIN TRY
    BEGIN TRANSACTION;

    -- ------------------------------------------------------------------------
    -- 1. Idempotency: Clear target data for Wave 15
    -- ------------------------------------------------------------------------
    DELETE FROM silver.ukhls_person_wave
    WHERE wave_number = 15;

    -- ------------------------------------------------------------------------
    -- 2. Step 1: Tokenize required columns from raw_line into temp staging table
    -- Excludes line 1 and line 2 (header lines). Extracts only target analytical ordinals.
    -- ------------------------------------------------------------------------
    DROP TABLE IF EXISTS #tokens;

    SELECT 
        r.row_id,
        s.ordinal,
        s.value
    INTO #tokens
    FROM bronze.uk_indresp_raw r
    CROSS APPLY STRING_SPLIT(r.raw_line, ';', 1) s
    WHERE r.row_id > 2 -- Skip dual header lines
      AND s.ordinal IN (
          1,    -- pidp
          3,    -- o_hidp
          4,    -- o_pno
          5,    -- o_hhorig
          6,    -- o_memorig
          7,    -- o_psu
          8,    -- o_strata
          9,    -- o_sampst
          10,   -- o_month
          11,   -- o_quarter
          13,   -- o_ioutcome
          14,   -- o_sex
          15,   -- o_dvage
          16,   -- o_birthy
          235,  -- o_jbstat
          410,  -- o_health
          1860, -- o_socialkid
          2095, 2096, 2097, 2098, 2099, 2100, 2101, 2102, 2103, 2104, 2105, 2106, -- o_scghqa..l
          2107, 2108, 2109, 2110, 2111, -- o_sclfsat1..7, o_sclfsato
          2114, -- o_scisolate
          2115, -- o_sclonely
          3158, -- o_netuse
          3343, -- o_age_dv
          3349, -- o_marstat_dv
          3364, -- o_ethn_dv
          3370, -- o_fimnnet_dv
          3375, -- o_gor_dv
          3376, -- o_urban_dv
          3382, -- o_agegr13_dv
          3390, -- o_nchild_dv
          3413, -- o_hiqual_dv
          3419, -- o_jbft_dv
          3456, -- o_scghq1_dv
          3457, -- o_scghq2_dv
          3458, -- o_sf12pcs_dv
          3459, -- o_sf12mcs_dv
          3476, -- o_indinus_lw
          3477, -- o_indinub_lw
          3479, -- o_indscus_lw
          3480, -- o_indscub_lw
          3482, -- o_ind5mus_lw
          3483  -- o_ind5mus_xw
      );

    CREATE CLUSTERED INDEX CIX_tokens ON #tokens(row_id, ordinal);

    -- ------------------------------------------------------------------------
    -- 3. Step 2: Detect and log any rejected rows (Data Quality Gate)
    -- ------------------------------------------------------------------------
    INSERT INTO silver.ukhls_rejected_records
    (
        batch_id, pidp_raw, rejection_reason, raw_data_sample, rejected_at
    )
    SELECT
        @batch_id,
        MAX(CASE WHEN s.ordinal = 1 THEN s.value END) AS pidp_raw,
        CASE
            WHEN MAX(CASE WHEN s.ordinal = 1 THEN s.value END) IS NULL THEN N'Missing primary longitudinal identifier (pidp is NULL)'
            WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 1 THEN s.value END) AS BIGINT) IS NULL THEN N'Malformed longitudinal identifier (pidp is non-numeric)'
            WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 1 THEN s.value END) AS BIGINT) <= 0 THEN N'Invalid longitudinal identifier (pidp <= 0)'
            ELSE N'Duplicate participant identifier in single wave'
        END AS rejection_reason,
        CONCAT(N'row_id=', s.row_id, N', pidp=', ISNULL(MAX(CASE WHEN s.ordinal = 1 THEN s.value END), N'NULL')),
        SYSUTCDATETIME()
    FROM #tokens s
    GROUP BY s.row_id
    HAVING MAX(CASE WHEN s.ordinal = 1 THEN s.value END) IS NULL
        OR TRY_CAST(MAX(CASE WHEN s.ordinal = 1 THEN s.value END) AS BIGINT) IS NULL
        OR TRY_CAST(MAX(CASE WHEN s.ordinal = 1 THEN s.value END) AS BIGINT) <= 0;

    DECLARE @rows_rejected BIGINT;
    SELECT @rows_rejected = COUNT_BIG(*)
    FROM silver.ukhls_rejected_records
    WHERE batch_id = @batch_id;

    -- ------------------------------------------------------------------------
    -- 4. Step 3: Transform & Insert Accepted Rows into Silver
    -- Transformations applied:
    --   - Pivot 57 ordinals to strongly-typed columns
    --   - Negative missing survey codes (-1..-9) converted to SQL NULL
    --   - Safe type casting for all numeric, financial, and survey weight fields
    -- ------------------------------------------------------------------------
    INSERT INTO silver.ukhls_person_wave
    (
        pidp, wave_number, wave_code, hidp, pno, interview_month, interview_quarter, interview_outcome,
        sampling_status, household_origin, member_origin, psu, strata,
        age_dv, dvage_enumerated, age_group_13, birth_year, sex, sex_label,
        marital_status, ethnicity, highest_qualification, employment_status, job_full_time,
        net_monthly_income, government_office_region, urban_rural, num_children,
        general_health, sf12_physical_component, sf12_mental_component, ghq_score_likert, ghq_score_caseness,
        ghq_concentration, ghq_sleep_loss, ghq_playing_useful_role, ghq_capable_decisions, ghq_constantly_strained,
        ghq_overcome_difficulties, ghq_enjoy_activities, ghq_face_up_problems, ghq_unhappy_depressed,
        ghq_losing_confidence, ghq_worthless, ghq_reasonably_happy,
        loneliness, loneliness_label, social_isolation, social_isolation_label,
        life_sat_health, life_sat_income, life_sat_housing, life_sat_leisure, life_sat_overall,
        social_with_kids, net_use,
        weight_indinus_lw, weight_indscus_lw, weight_indinub_lw, weight_indscub_lw, weight_ind5mus_lw, weight_ind5mus_xw,
        _batch_id, _source_table, _created_at
    )
    SELECT
        TRY_CAST(MAX(CASE WHEN s.ordinal = 1 THEN s.value END) AS BIGINT) AS pidp,
        15 AS wave_number,
        'o' AS wave_code,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3 THEN s.value END) AS BIGINT) > 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3 THEN s.value END) AS BIGINT) END AS hidp,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 4 THEN s.value END) AS INT) > 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 4 THEN s.value END) AS INT) END AS pno,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 10 THEN s.value END) AS INT) > 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 10 THEN s.value END) AS INT) END AS interview_month,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 11 THEN s.value END) AS INT) > 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 11 THEN s.value END) AS INT) END AS interview_quarter,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 13 THEN s.value END) AS INT) > 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 13 THEN s.value END) AS INT) END AS interview_outcome,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 9 THEN s.value END) AS INT) > 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 9 THEN s.value END) AS INT) END AS sampling_status,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 5 THEN s.value END) AS INT) > 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 5 THEN s.value END) AS INT) END AS household_origin,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 6 THEN s.value END) AS INT) > 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 6 THEN s.value END) AS INT) END AS member_origin,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 7 THEN s.value END) AS BIGINT) > 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 7 THEN s.value END) AS BIGINT) END AS psu,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 8 THEN s.value END) AS BIGINT) > 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 8 THEN s.value END) AS BIGINT) END AS strata,

        -- Demographics
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3343 THEN s.value END) AS INT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3343 THEN s.value END) AS INT) END AS age_dv,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 15 THEN s.value END) AS INT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 15 THEN s.value END) AS INT) END AS dvage_enumerated,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3382 THEN s.value END) AS INT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3382 THEN s.value END) AS INT) END AS age_group_13,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 16 THEN s.value END) AS INT) >= 1900 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 16 THEN s.value END) AS INT) END AS birth_year,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 14 THEN s.value END) AS INT) IN (1, 2) THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 14 THEN s.value END) AS TINYINT) END AS sex,
        CASE
            WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 14 THEN s.value END) AS INT) = 1 THEN 'Male'
            WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 14 THEN s.value END) AS INT) = 2 THEN 'Female'
            ELSE 'Unknown'
        END AS sex_label,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3349 THEN s.value END) AS INT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3349 THEN s.value END) AS INT) END AS marital_status,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3364 THEN s.value END) AS INT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3364 THEN s.value END) AS INT) END AS ethnicity,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3413 THEN s.value END) AS INT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3413 THEN s.value END) AS INT) END AS highest_qualification,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 235 THEN s.value END) AS INT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 235 THEN s.value END) AS INT) END AS employment_status,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3419 THEN s.value END) AS INT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3419 THEN s.value END) AS INT) END AS job_full_time,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3370 THEN s.value END) AS DECIMAL(18, 4)) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3370 THEN s.value END) AS DECIMAL(18, 4)) END AS net_monthly_income,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3375 THEN s.value END) AS INT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3375 THEN s.value END) AS INT) END AS government_office_region,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3376 THEN s.value END) AS INT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3376 THEN s.value END) AS INT) END AS urban_rural,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3390 THEN s.value END) AS INT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3390 THEN s.value END) AS INT) END AS num_children,

        -- Health & Well-being
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 410 THEN s.value END) AS INT) BETWEEN 1 AND 5 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 410 THEN s.value END) AS INT) END AS general_health,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3458 THEN s.value END) AS DECIMAL(6, 2)) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3458 THEN s.value END) AS DECIMAL(6, 2)) END AS sf12_physical_component,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3459 THEN s.value END) AS DECIMAL(6, 2)) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3459 THEN s.value END) AS DECIMAL(6, 2)) END AS sf12_mental_component,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3456 THEN s.value END) AS INT) BETWEEN 0 AND 36 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3456 THEN s.value END) AS INT) END AS ghq_score_likert,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3457 THEN s.value END) AS INT) BETWEEN 0 AND 12 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3457 THEN s.value END) AS INT) END AS ghq_score_caseness,

        -- GHQ Items
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2095 THEN s.value END) AS INT) BETWEEN 1 AND 4 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2095 THEN s.value END) AS INT) END AS ghq_concentration,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2096 THEN s.value END) AS INT) BETWEEN 1 AND 4 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2096 THEN s.value END) AS INT) END AS ghq_sleep_loss,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2097 THEN s.value END) AS INT) BETWEEN 1 AND 4 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2097 THEN s.value END) AS INT) END AS ghq_playing_useful_role,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2098 THEN s.value END) AS INT) BETWEEN 1 AND 4 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2098 THEN s.value END) AS INT) END AS ghq_capable_decisions,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2099 THEN s.value END) AS INT) BETWEEN 1 AND 4 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2099 THEN s.value END) AS INT) END AS ghq_constantly_strained,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2100 THEN s.value END) AS INT) BETWEEN 1 AND 4 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2100 THEN s.value END) AS INT) END AS ghq_overcome_difficulties,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2101 THEN s.value END) AS INT) BETWEEN 1 AND 4 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2101 THEN s.value END) AS INT) END AS ghq_enjoy_activities,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2102 THEN s.value END) AS INT) BETWEEN 1 AND 4 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2102 THEN s.value END) AS INT) END AS ghq_face_up_problems,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2103 THEN s.value END) AS INT) BETWEEN 1 AND 4 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2103 THEN s.value END) AS INT) END AS ghq_unhappy_depressed,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2104 THEN s.value END) AS INT) BETWEEN 1 AND 4 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2104 THEN s.value END) AS INT) END AS ghq_losing_confidence,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2105 THEN s.value END) AS INT) BETWEEN 1 AND 4 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2105 THEN s.value END) AS INT) END AS ghq_worthless,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2106 THEN s.value END) AS INT) BETWEEN 1 AND 4 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2106 THEN s.value END) AS INT) END AS ghq_reasonably_happy,

        -- Loneliness & Isolation
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2115 THEN s.value END) AS INT) BETWEEN 1 AND 3 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2115 THEN s.value END) AS INT) END AS loneliness,
        CASE
            WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2115 THEN s.value END) AS INT) = 1 THEN 'Hardly ever/never'
            WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2115 THEN s.value END) AS INT) = 2 THEN 'Some of the time'
            WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2115 THEN s.value END) AS INT) = 3 THEN 'Often'
            ELSE NULL
        END AS loneliness_label,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2114 THEN s.value END) AS INT) BETWEEN 1 AND 3 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2114 THEN s.value END) AS INT) END AS social_isolation,
        CASE
            WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2114 THEN s.value END) AS INT) = 1 THEN 'Hardly ever/never'
            WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2114 THEN s.value END) AS INT) = 2 THEN 'Some of the time'
            WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2114 THEN s.value END) AS INT) = 3 THEN 'Often'
            ELSE NULL
        END AS social_isolation_label,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2107 THEN s.value END) AS INT) BETWEEN 1 AND 7 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2107 THEN s.value END) AS INT) END AS life_sat_health,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2108 THEN s.value END) AS INT) BETWEEN 1 AND 7 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2108 THEN s.value END) AS INT) END AS life_sat_income,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2109 THEN s.value END) AS INT) BETWEEN 1 AND 7 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2109 THEN s.value END) AS INT) END AS life_sat_housing,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2110 THEN s.value END) AS INT) BETWEEN 1 AND 7 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2110 THEN s.value END) AS INT) END AS life_sat_leisure,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2111 THEN s.value END) AS INT) BETWEEN 1 AND 7 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 2111 THEN s.value END) AS INT) END AS life_sat_overall,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 1860 THEN s.value END) AS INT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 1860 THEN s.value END) AS INT) END AS social_with_kids,

        -- Digital
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3158 THEN s.value END) AS INT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3158 THEN s.value END) AS INT) END AS net_use,

        -- Survey Weights
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3476 THEN s.value END) AS FLOAT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3476 THEN s.value END) AS FLOAT) END AS weight_indinus_lw,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3479 THEN s.value END) AS FLOAT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3479 THEN s.value END) AS FLOAT) END AS weight_indscus_lw,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3477 THEN s.value END) AS FLOAT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3477 THEN s.value END) AS FLOAT) END AS weight_indinub_lw,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3480 THEN s.value END) AS FLOAT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3480 THEN s.value END) AS FLOAT) END AS weight_indscub_lw,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3482 THEN s.value END) AS FLOAT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3482 THEN s.value END) AS FLOAT) END AS weight_ind5mus_lw,
        CASE WHEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3483 THEN s.value END) AS FLOAT) >= 0 THEN TRY_CAST(MAX(CASE WHEN s.ordinal = 3483 THEN s.value END) AS FLOAT) END AS weight_ind5mus_xw,

        @batch_id,
        @source_table,
        SYSUTCDATETIME()
    FROM #tokens s
    GROUP BY s.row_id
    HAVING MAX(CASE WHEN s.ordinal = 1 THEN s.value END) IS NOT NULL
       AND TRY_CAST(MAX(CASE WHEN s.ordinal = 1 THEN s.value END) AS BIGINT) > 0;

    DECLARE @rows_written BIGINT;
    SELECT @rows_written = COUNT_BIG(*)
    FROM silver.ukhls_person_wave
    WHERE _batch_id = @batch_id;

    -- Total data rows in bronze (excluding 2 header rows)
    DECLARE @rows_read BIGINT;
    SELECT @rows_read = COUNT_BIG(*) - 2
    FROM bronze.uk_indresp_raw;

    DROP TABLE IF EXISTS #tokens;

    COMMIT TRANSACTION;

    -- Update transformation log with SUCCESS
    UPDATE silver.ukhls_transformation_log
    SET finished_at = SYSUTCDATETIME(),
        rows_read = @rows_read,
        rows_written = @rows_written,
        rows_rejected = @rows_rejected,
        status = 'SUCCESS',
        message = CONCAT('Successfully transformed UKHLS from bronze.uk_indresp_raw. Read: ', @rows_read, ', Written: ', @rows_written, ', Rejected: ', @rows_rejected)
    WHERE transformation_id = @transformation_id;

    PRINT '=======================================================';
    PRINT 'Transformation Completed Successfully!';
    PRINT 'Batch ID:       ' + CAST(@batch_id AS VARCHAR(50));
    PRINT 'Rows Read:      ' + CAST(@rows_read AS VARCHAR(20));
    PRINT 'Rows Written:   ' + CAST(@rows_written AS VARCHAR(20));
    PRINT 'Rows Rejected:  ' + CAST(@rows_rejected AS VARCHAR(20));
    PRINT 'Reconciliation: ' + CASE WHEN @rows_read = (@rows_written + @rows_rejected) THEN 'MATCH (100% accounted for)' ELSE 'MISMATCH' END;
    PRINT '=======================================================';

END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    DROP TABLE IF EXISTS #tokens;

    DECLARE @error_msg NVARCHAR(2000) = ERROR_MESSAGE();

    UPDATE silver.ukhls_transformation_log
    SET finished_at = SYSUTCDATETIME(),
        status = 'FAILED',
        message = @error_msg
    WHERE transformation_id = @transformation_id;

    PRINT 'Transformation Failed: ' + @error_msg;
    THROW;
END CATCH;
GO
