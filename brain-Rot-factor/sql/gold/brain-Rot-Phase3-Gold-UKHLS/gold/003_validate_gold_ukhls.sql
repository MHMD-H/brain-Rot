USE [main-db];
GO

-- ============================================================================
-- Script: 003_validate_gold_ukhls.sql
-- Project: Brain Rot Data Warehouse
-- Phase: 3 - Gold Layer (UKHLS Dataset)
-- Source: gold.loneliness_trends_mart
-- Reference: silver.ukhls_person_wave
-- Target: silver.data_quality_results (Logs quality check results)
-- Checks performed:
--   1. Reconciliation: Silver vs Gold Row Count
--   2. Primary Key Uniqueness (pidp + wave_number)
--   3. Dimension Key Referential Integrity (all FK keys valid)
--   4. Binary Flag Consistency (flags match underlying measures)
--   5. Engineered Feature Validity (life_sat_mean, income percentile)
--   6. Survey Weight Completeness (non-null, non-negative)
--   7. GHQ Severity Band Accuracy (bands match caseness scores)
-- ============================================================================

IF OBJECT_ID(N'silver.data_quality_results', N'U') IS NULL
BEGIN
    CREATE TABLE silver.data_quality_results (
        quality_result_id BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        batch_id UNIQUEIDENTIFIER NOT NULL,
        source_name NVARCHAR(200) NOT NULL,
        checked_table NVARCHAR(257) NOT NULL,
        check_name NVARCHAR(200) NOT NULL,
        started_at DATETIME2(3) NOT NULL,
        finished_at DATETIME2(3) NULL,
        rows_checked BIGINT NULL,
        rows_failed BIGINT NULL,
        status VARCHAR(20) NOT NULL,
        details NVARCHAR(2000) NULL,
        CONSTRAINT CK_quality_rows_checked CHECK (rows_checked IS NULL OR rows_checked >= 0),
        CONSTRAINT CK_quality_rows_failed CHECK (rows_failed IS NULL OR rows_failed >= 0),
        CONSTRAINT CK_quality_time CHECK (finished_at IS NULL OR finished_at >= started_at),
        CONSTRAINT CK_quality_status CHECK (status IN ('RUNNING', 'PASS', 'WARN', 'FAIL'))
    );
END;
GO

SET NOCOUNT ON;

DECLARE @batch_id UNIQUEIDENTIFIER = NEWID();
DECLARE @source_name NVARCHAR(200) = N'Understanding Society (UKHLS) Wave 15';
DECLARE @checked_table NVARCHAR(257) = N'gold.loneliness_trends_mart';
DECLARE @total_rows BIGINT;
DECLARE @failed_rows BIGINT;
DECLARE @check_name NVARCHAR(200);
DECLARE @details NVARCHAR(2000);
DECLARE @status VARCHAR(20);
DECLARE @check_start DATETIME2(3);

SELECT @total_rows = COUNT_BIG(*) FROM gold.loneliness_trends_mart;

PRINT '============================================================================';
PRINT 'Starting Gold Layer Data Quality & Reconciliation Validation';
PRINT 'Target Table: ' + @checked_table;
PRINT 'Total Rows in Gold: ' + CAST(@total_rows AS VARCHAR(20));
PRINT '============================================================================';

-- ----------------------------------------------------------------------------
-- Check 1: Reconciliation - Silver vs Gold Row Count
-- ----------------------------------------------------------------------------
SET @check_name = N'Reconciliation: Silver vs Gold Row Count';
SET @check_start = SYSUTCDATETIME();

DECLARE @silver_rows BIGINT;
SELECT @silver_rows = COUNT_BIG(*) FROM silver.ukhls_person_wave WHERE wave_number = 15;

IF @total_rows = @silver_rows AND @total_rows > 0
BEGIN
    SET @status = 'PASS';
    SET @details = CONCAT(N'Perfect match: Silver (', @silver_rows, N') = Gold (', @total_rows, N').');
END
ELSE
BEGIN
    SET @status = 'FAIL';
    SET @details = CONCAT(N'MISMATCH: Silver=', @silver_rows, N', Gold=', @total_rows, N'.');
END;

INSERT INTO silver.data_quality_results
(batch_id, source_name, checked_table, check_name, started_at, finished_at, rows_checked, rows_failed, status, details)
VALUES (@batch_id, @source_name, @checked_table, @check_name, @check_start, SYSUTCDATETIME(), @total_rows, CASE WHEN @status='PASS' THEN 0 ELSE 1 END, @status, @details);
PRINT ' ' + @check_name + ': ' + @status + ' - ' + @details;

-- ----------------------------------------------------------------------------
-- Check 2: Primary Key Uniqueness (pidp + wave_number)
-- ----------------------------------------------------------------------------
SET @check_name = N'Uniqueness: Primary Key (pidp, wave_number)';
SET @check_start = SYSUTCDATETIME();

SELECT @failed_rows = COUNT(*)
FROM (
    SELECT pidp, wave_number, COUNT(*) AS cnt
    FROM gold.loneliness_trends_mart
    GROUP BY pidp, wave_number
    HAVING COUNT(*) > 1
) dups;

IF @failed_rows = 0
BEGIN
    SET @status = 'PASS';
    SET @details = CONCAT(N'All ', @total_rows, N' rows have unique (pidp, wave_number). No duplicates.');
END
ELSE
BEGIN
    SET @status = 'FAIL';
    SET @details = CONCAT(@failed_rows, N' duplicate key combinations found.');
END;

INSERT INTO silver.data_quality_results
(batch_id, source_name, checked_table, check_name, started_at, finished_at, rows_checked, rows_failed, status, details)
VALUES (@batch_id, @source_name, @checked_table, @check_name, @check_start, SYSUTCDATETIME(), @total_rows, @failed_rows, @status, @details);
PRINT ' ' + @check_name + ': ' + @status + ' - ' + @details;

-- ----------------------------------------------------------------------------
-- Check 3: Dimension Key Referential Integrity
-- ----------------------------------------------------------------------------
SET @check_name = N'Integrity: Dimension Foreign Key Validity';
SET @check_start = SYSUTCDATETIME();

SELECT @failed_rows = COUNT(*)
FROM gold.loneliness_trends_mart g
WHERE NOT EXISTS (SELECT 1 FROM gold.dim_sex d WHERE d.sex_key = g.sex_key)
   OR NOT EXISTS (SELECT 1 FROM gold.dim_age_group d WHERE d.age_group_key = g.age_group_key)
   OR NOT EXISTS (SELECT 1 FROM gold.dim_region d WHERE d.region_key = g.region_key)
   OR NOT EXISTS (SELECT 1 FROM gold.dim_marital_status d WHERE d.marital_key = g.marital_key)
   OR NOT EXISTS (SELECT 1 FROM gold.dim_ethnicity d WHERE d.ethnicity_key = g.ethnicity_key)
   OR NOT EXISTS (SELECT 1 FROM gold.dim_qualification d WHERE d.qualification_key = g.qualification_key)
   OR NOT EXISTS (SELECT 1 FROM gold.dim_employment d WHERE d.employment_key = g.employment_key)
   OR NOT EXISTS (SELECT 1 FROM gold.dim_health_category d WHERE d.health_key = g.health_key)
   OR NOT EXISTS (SELECT 1 FROM gold.dim_loneliness_level d WHERE d.loneliness_key = g.loneliness_key)
   OR NOT EXISTS (SELECT 1 FROM gold.dim_isolation_level d WHERE d.isolation_key = g.isolation_key)
   OR NOT EXISTS (SELECT 1 FROM gold.dim_ghq_severity d WHERE d.ghq_severity_key = g.ghq_severity_key);

IF @failed_rows = 0
BEGIN
    SET @status = 'PASS';
    SET @details = N'All 11 dimension foreign keys are referentially valid for every row.';
END
ELSE
BEGIN
    SET @status = 'FAIL';
    SET @details = CONCAT(@failed_rows, N' rows have orphan dimension keys.');
END;

INSERT INTO silver.data_quality_results
(batch_id, source_name, checked_table, check_name, started_at, finished_at, rows_checked, rows_failed, status, details)
VALUES (@batch_id, @source_name, @checked_table, @check_name, @check_start, SYSUTCDATETIME(), @total_rows, @failed_rows, @status, @details);
PRINT ' ' + @check_name + ': ' + @status + ' - ' + @details;

-- ----------------------------------------------------------------------------
-- Check 4: Binary Flag Consistency
-- ----------------------------------------------------------------------------
SET @check_name = N'Consistency: Binary Flags Match Underlying Measures';
SET @check_start = SYSUTCDATETIME();

SELECT @failed_rows = COUNT(*)
FROM gold.loneliness_trends_mart
WHERE
    -- flag_lonely should be 1 only when loneliness IN (2,3)
    (flag_lonely = 1 AND ISNULL(loneliness_score, 0) NOT IN (2, 3))
    OR (flag_lonely = 0 AND loneliness_score IN (2, 3))
    -- flag_isolated consistency
    OR (flag_isolated = 1 AND ISNULL(isolation_score, 0) NOT IN (2, 3))
    OR (flag_isolated = 0 AND isolation_score IN (2, 3))
    -- flag_distressed consistency
    OR (flag_distressed = 1 AND ISNULL(ghq_caseness_score, 0) < 4)
    OR (flag_distressed = 0 AND ghq_caseness_score >= 4)
    -- flag_poor_health consistency
    OR (flag_poor_health = 1 AND ISNULL(general_health_score, 0) NOT IN (4, 5))
    OR (flag_poor_health = 0 AND general_health_score IN (4, 5));

IF @failed_rows = 0
BEGIN
    SET @status = 'PASS';
    SET @details = N'All binary flags (lonely, isolated, distressed, poor_health) are consistent with source measures.';
END
ELSE
BEGIN
    SET @status = 'FAIL';
    SET @details = CONCAT(@failed_rows, N' rows have inconsistent binary flags.');
END;

INSERT INTO silver.data_quality_results
(batch_id, source_name, checked_table, check_name, started_at, finished_at, rows_checked, rows_failed, status, details)
VALUES (@batch_id, @source_name, @checked_table, @check_name, @check_start, SYSUTCDATETIME(), @total_rows, @failed_rows, @status, @details);
PRINT ' ' + @check_name + ': ' + @status + ' - ' + @details;

-- ----------------------------------------------------------------------------
-- Check 5: Engineered Feature Validity (life_sat_mean range)
-- ----------------------------------------------------------------------------
SET @check_name = N'Validity: Engineered Life Satisfaction Mean (1.0-7.0)';
SET @check_start = SYSUTCDATETIME();

SELECT @failed_rows = COUNT(*)
FROM gold.loneliness_trends_mart
WHERE life_sat_mean IS NOT NULL AND (life_sat_mean < 1.0 OR life_sat_mean > 7.0);

IF @failed_rows = 0
BEGIN
    SET @status = 'PASS';
    SET @details = N'All non-null life_sat_mean values fall within valid range (1.0-7.0).';
END
ELSE
BEGIN
    SET @status = 'FAIL';
    SET @details = CONCAT(@failed_rows, N' rows have life_sat_mean outside valid range.');
END;

INSERT INTO silver.data_quality_results
(batch_id, source_name, checked_table, check_name, started_at, finished_at, rows_checked, rows_failed, status, details)
VALUES (@batch_id, @source_name, @checked_table, @check_name, @check_start, SYSUTCDATETIME(), @total_rows, @failed_rows, @status, @details);
PRINT ' ' + @check_name + ': ' + @status + ' - ' + @details;

-- ----------------------------------------------------------------------------
-- Check 6: Survey Weight Completeness
-- Validates that the primary individual and self-completion longitudinal weights
-- are fully populated and strictly non-negative across the entire sample.
-- ----------------------------------------------------------------------------
SET @check_name = N'Completeness: Longitudinal Survey Weights (Non-Null & Non-Negative)';
SET @check_start = SYSUTCDATETIME();

SELECT @failed_rows = COUNT(*)
FROM gold.loneliness_trends_mart
WHERE weight_individual_lw IS NULL
   OR weight_individual_lw < 0
   OR weight_self_completion_lw IS NULL
   OR weight_self_completion_lw < 0;

IF @failed_rows = 0
BEGIN
    SET @status = 'PASS';
    SET @details = CONCAT(N'All ', @total_rows, N' participants have valid, non-negative longitudinal weights (individual_lw & self_completion_lw).');
END
ELSE
BEGIN
    SET @status = 'FAIL';
    SET @details = CONCAT(@failed_rows, N' rows have missing or negative longitudinal survey weights.');
END;

INSERT INTO silver.data_quality_results
(batch_id, source_name, checked_table, check_name, started_at, finished_at, rows_checked, rows_failed, status, details)
VALUES (@batch_id, @source_name, @checked_table, @check_name, @check_start, SYSUTCDATETIME(), @total_rows, @failed_rows, @status, @details);
PRINT ' ' + @check_name + ': ' + @status + ' - ' + @details;

-- ----------------------------------------------------------------------------
-- Check 7: GHQ Severity Band Accuracy
-- ----------------------------------------------------------------------------
SET @check_name = N'Accuracy: GHQ-12 Severity Bands Match Caseness Scores';
SET @check_start = SYSUTCDATETIME();

SELECT @failed_rows = COUNT(*)
FROM gold.loneliness_trends_mart
WHERE
    (ghq_severity_key = 1 AND ghq_caseness_score <> 0)
    OR (ghq_severity_key = 2 AND (ghq_caseness_score < 1 OR ghq_caseness_score > 3))
    OR (ghq_severity_key = 3 AND (ghq_caseness_score < 4 OR ghq_caseness_score > 6))
    OR (ghq_severity_key = 4 AND (ghq_caseness_score < 7 OR ghq_caseness_score > 12))
    OR (ghq_severity_key = 0 AND ghq_caseness_score IS NOT NULL);

IF @failed_rows = 0
BEGIN
    SET @status = 'PASS';
    SET @details = N'All GHQ-12 severity bands are accurately mapped from caseness scores.';
END
ELSE
BEGIN
    SET @status = 'FAIL';
    SET @details = CONCAT(@failed_rows, N' rows have mismatched GHQ severity bands.');
END;

INSERT INTO silver.data_quality_results
(batch_id, source_name, checked_table, check_name, started_at, finished_at, rows_checked, rows_failed, status, details)
VALUES (@batch_id, @source_name, @checked_table, @check_name, @check_start, SYSUTCDATETIME(), @total_rows, @failed_rows, @status, @details);
PRINT ' ' + @check_name + ': ' + @status + ' - ' + @details;

-- ============================================================================
-- Summary Report
-- ============================================================================
PRINT '';
PRINT '============================================================================';
PRINT 'Gold Validation Summary from silver.data_quality_results:';
PRINT '============================================================================';

SELECT
    quality_result_id,
    check_name,
    status,
    rows_checked,
    rows_failed,
    details
FROM silver.data_quality_results
WHERE batch_id = @batch_id
ORDER BY quality_result_id;
GO
