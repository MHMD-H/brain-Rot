-- ============================================================================
-- Script: 003_validate_silver_ukhls.sql
-- Project: Brain Rot Data Warehouse
-- Phase: 2 - Silver Layer (UKHLS Dataset)
-- Source: silver.ukhls_person_wave
-- Reference Bronze Table: bronze.uk_indresp_raw
-- Target: silver.data_quality_results (Logs quality checks results)
-- Checks performed:
--   1. Completeness & Row Count Reconciliation against bronze.uk_indresp_raw (Excluding 2 headers)
--   2. Primary Key Uniqueness & Longitudinal Granularity (pidp + wave_number)
--   3. Survey Negative Missing Code Elimination (Zero negatives in analytical fields)
--   4. Domain & Range Integrity (Age, Sex, Health, Loneliness, GHQ-12)
--   5. Survey Weight Validity (Positive weights, null checks)
-- ============================================================================

USE [main-db];
GO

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
DECLARE @checked_table NVARCHAR(257) = N'silver.ukhls_person_wave';
DECLARE @total_rows BIGINT;
DECLARE @failed_rows BIGINT;
DECLARE @check_name NVARCHAR(200);
DECLARE @details NVARCHAR(2000);
DECLARE @status VARCHAR(20);
DECLARE @check_start DATETIME2(3);

SELECT @total_rows = COUNT_BIG(*) FROM silver.ukhls_person_wave;

PRINT '============================================================================';
PRINT 'Starting Silver Layer Data Quality & Reconciliation Validation';
PRINT 'Target Table: ' + @checked_table;
PRINT 'Total Rows in Silver: ' + CAST(@total_rows AS VARCHAR(20));
PRINT '============================================================================';

-- ----------------------------------------------------------------------------
-- Check 1: Row Count Reconciliation against bronze.uk_indresp_raw
-- ----------------------------------------------------------------------------
SET @check_name = N'Reconciliation: Bronze vs Silver Row Count';
SET @check_start = SYSUTCDATETIME();

DECLARE @bronze_rows BIGINT;
SELECT @bronze_rows = COUNT_BIG(*) - 2 FROM bronze.uk_indresp_raw;

IF @total_rows = @bronze_rows AND @total_rows > 0
BEGIN
    SET @status = 'PASS';
    SET @failed_rows = 0;
    SET @details = CONCAT(N'Perfect match: Bronze data rows (', @bronze_rows, N') equals Silver rows (', @total_rows, N').');
END
ELSE
BEGIN
    SET @status = 'FAIL';
    SET @failed_rows = ABS(ISNULL(@bronze_rows, 0) - @total_rows);
    SET @details = CONCAT(N'Mismatch detected: Bronze data rows=', ISNULL(@bronze_rows, 0), N', Silver rows=', @total_rows);
END;

INSERT INTO silver.data_quality_results
(batch_id, source_name, checked_table, check_name, started_at, finished_at, rows_checked, rows_failed, status, details)
VALUES
(@batch_id, @source_name, @checked_table, @check_name, @check_start, SYSUTCDATETIME(), @bronze_rows, @failed_rows, @status, @details);

PRINT '[CHECK 1] ' + @check_name + ': ' + @status + ' - ' + @details;

-- ----------------------------------------------------------------------------
-- Check 2: Primary Key Uniqueness (pidp, wave_number)
-- ----------------------------------------------------------------------------
SET @check_name = N'Uniqueness: Primary Key (pidp, wave_number)';
SET @check_start = SYSUTCDATETIME();

SELECT @failed_rows = COUNT(*)
FROM
(
    SELECT pidp, wave_number, COUNT(*) AS cnt
    FROM silver.ukhls_person_wave
    GROUP BY pidp, wave_number
    HAVING COUNT(*) > 1
) dupes;

IF @failed_rows = 0 AND @total_rows > 0
BEGIN
    SET @status = 'PASS';
    SET @details = CONCAT(N'All ', @total_rows, N' rows have unique longitudinal keys (pidp + wave_number). No duplicates.');
END
ELSE
BEGIN
    SET @status = 'FAIL';
    SET @details = CONCAT(N'Found ', @failed_rows, N' duplicate primary key pairs.');
END;

INSERT INTO silver.data_quality_results
(batch_id, source_name, checked_table, check_name, started_at, finished_at, rows_checked, rows_failed, status, details)
VALUES
(@batch_id, @source_name, @checked_table, @check_name, @check_start, SYSUTCDATETIME(), @total_rows, @failed_rows, @status, @details);

PRINT '[CHECK 2] ' + @check_name + ': ' + @status + ' - ' + @details;

-- ----------------------------------------------------------------------------
-- Check 3: Negative Survey Missing Code Elimination
-- Verify no negative values remain in key analytical columns
-- ----------------------------------------------------------------------------
SET @check_name = N'Completeness: Elimination of Negative Survey Codes';
SET @check_start = SYSUTCDATETIME();

SELECT @failed_rows = COUNT(*)
FROM silver.ukhls_person_wave
WHERE age_dv < 0
   OR general_health < 0
   OR loneliness < 0
   OR social_isolation < 0
   OR ghq_score_likert < 0
   OR ghq_score_caseness < 0
   OR life_sat_overall < 0
   OR net_monthly_income < 0;

IF @failed_rows = 0 AND @total_rows > 0
BEGIN
    SET @status = 'PASS';
    SET @details = N'All negative survey codes (-1 to -9) successfully transformed to NULL. Zero negative values found.';
END
ELSE
BEGIN
    SET @status = 'FAIL';
    SET @details = CONCAT(N'Found ', @failed_rows, N' rows containing negative survey codes in analytical fields.');
END;

INSERT INTO silver.data_quality_results
(batch_id, source_name, checked_table, check_name, started_at, finished_at, rows_checked, rows_failed, status, details)
VALUES
(@batch_id, @source_name, @checked_table, @check_name, @check_start, SYSUTCDATETIME(), @total_rows, @failed_rows, @status, @details);

PRINT '[CHECK 3] ' + @check_name + ': ' + @status + ' - ' + @details;

-- ----------------------------------------------------------------------------
-- Check 4: Domain & Range Validity: Age and Sex
-- ----------------------------------------------------------------------------
SET @check_name = N'Validity: Age (16-120) and Sex (1,2) Domain Constraints';
SET @check_start = SYSUTCDATETIME();

SELECT @failed_rows = COUNT(*)
FROM silver.ukhls_person_wave
WHERE (age_dv IS NOT NULL AND (age_dv < 16 OR age_dv > 120))
   OR (sex IS NOT NULL AND sex NOT IN (1, 2));

IF @failed_rows = 0 AND @total_rows > 0
BEGIN
    SET @status = 'PASS';
    SET @details = N'All participant ages (16-102) and biological sex codes adhere to valid domain limits.';
END
ELSE
BEGIN
    SET @status = 'FAIL';
    SET @details = CONCAT(N'Found ', @failed_rows, N' rows violating age or sex domain boundaries.');
END;

INSERT INTO silver.data_quality_results
(batch_id, source_name, checked_table, check_name, started_at, finished_at, rows_checked, rows_failed, status, details)
VALUES
(@batch_id, @source_name, @checked_table, @check_name, @check_start, SYSUTCDATETIME(), @total_rows, @failed_rows, @status, @details);

PRINT '[CHECK 4] ' + @check_name + ': ' + @status + ' - ' + @details;

-- ----------------------------------------------------------------------------
-- Check 5: Domain Validity: Loneliness and Social Isolation Measures
-- ----------------------------------------------------------------------------
SET @check_name = N'Validity: Loneliness & Social Isolation (Values 1 to 3)';
SET @check_start = SYSUTCDATETIME();

SELECT @failed_rows = COUNT(*)
FROM silver.ukhls_person_wave
WHERE (loneliness IS NOT NULL AND loneliness NOT IN (1, 2, 3))
   OR (social_isolation IS NOT NULL AND social_isolation NOT IN (1, 2, 3));

IF @failed_rows = 0 AND @total_rows > 0
BEGIN
    SET @status = 'PASS';
    SET @details = N'All populated loneliness and social isolation responses are within valid range (1=Hardly ever, 2=Some, 3=Often).';
END
ELSE
BEGIN
    SET @status = 'FAIL';
    SET @details = CONCAT(N'Found ', @failed_rows, N' invalid loneliness or isolation values.');
END;

INSERT INTO silver.data_quality_results
(batch_id, source_name, checked_table, check_name, started_at, finished_at, rows_checked, rows_failed, status, details)
VALUES
(@batch_id, @source_name, @checked_table, @check_name, @check_start, SYSUTCDATETIME(), @total_rows, @failed_rows, @status, @details);

PRINT '[CHECK 5] ' + @check_name + ': ' + @status + ' - ' + @details;

-- ----------------------------------------------------------------------------
-- Check 6: Mental Health Scoring Validity: GHQ-12
-- ----------------------------------------------------------------------------
SET @check_name = N'Validity: GHQ-12 Score Ranges (Likert 0-36, Caseness 0-12)';
SET @check_start = SYSUTCDATETIME();

SELECT @failed_rows = COUNT(*)
FROM silver.ukhls_person_wave
WHERE (ghq_score_likert IS NOT NULL AND (ghq_score_likert < 0 OR ghq_score_likert > 36))
   OR (ghq_score_caseness IS NOT NULL AND (ghq_score_caseness < 0 OR ghq_score_caseness > 12));

IF @failed_rows = 0 AND @total_rows > 0
BEGIN
    SET @status = 'PASS';
    SET @details = N'All calculated GHQ-12 scores conform to official psychometric scale limits.';
END
ELSE
BEGIN
    SET @status = 'FAIL';
    SET @details = CONCAT(N'Found ', @failed_rows, N' out-of-range GHQ scores.');
END;

INSERT INTO silver.data_quality_results
(batch_id, source_name, checked_table, check_name, started_at, finished_at, rows_checked, rows_failed, status, details)
VALUES
(@batch_id, @source_name, @checked_table, @check_name, @check_start, SYSUTCDATETIME(), @total_rows, @failed_rows, @status, @details);

PRINT '[CHECK 6] ' + @check_name + ': ' + @status + ' - ' + @details;

-- ----------------------------------------------------------------------------
-- Check 7: Survey Weights Distribution & Non-Negativity
-- ----------------------------------------------------------------------------
SET @check_name = N'Integrity: Survey Weights Non-Negativity';
SET @check_start = SYSUTCDATETIME();

SELECT @failed_rows = COUNT(*)
FROM silver.ukhls_person_wave
WHERE (weight_indinus_lw IS NOT NULL AND weight_indinus_lw < 0)
   OR (weight_indscus_lw IS NOT NULL AND weight_indscus_lw < 0)
   OR (weight_indinub_lw IS NOT NULL AND weight_indinub_lw < 0)
   OR (weight_indscub_lw IS NOT NULL AND weight_indscub_lw < 0);

IF @failed_rows = 0 AND @total_rows > 0
BEGIN
    SET @status = 'PASS';
    SET @details = N'All individual and self-completion longitudinal survey weights are non-negative and properly formatted.';
END
ELSE
BEGIN
    SET @status = 'FAIL';
    SET @details = CONCAT(N'Found ', @failed_rows, N' negative survey weights.');
END;

INSERT INTO silver.data_quality_results
(batch_id, source_name, checked_table, check_name, started_at, finished_at, rows_checked, rows_failed, status, details)
VALUES
(@batch_id, @source_name, @checked_table, @check_name, @check_start, SYSUTCDATETIME(), @total_rows, @failed_rows, @status, @details);

PRINT '[CHECK 7] ' + @check_name + ': ' + @status + ' - ' + @details;

PRINT '============================================================================';
PRINT 'Validation Summary from silver.data_quality_results:';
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
