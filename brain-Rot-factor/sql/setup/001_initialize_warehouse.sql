USE [main-db];
GO

-- Run this script in an existing SQL Server database selected in SSMS.
-- Order: create the three layers, then file inventory, ingestion history,
-- transformation history, and quality results. No study tables are defined here.

IF SCHEMA_ID(N'bronze') IS NULL EXEC(N'CREATE SCHEMA bronze');
IF SCHEMA_ID(N'silver') IS NULL EXEC(N'CREATE SCHEMA silver');
IF SCHEMA_ID(N'gold') IS NULL EXEC(N'CREATE SCHEMA gold');
GO

-- One record per registered source file. Hashes are SHA-256 hex strings computed
-- by the ingestion process; verification is recorded only after comparison.
IF OBJECT_ID(N'bronze.source_files', N'U') IS NULL
BEGIN
    CREATE TABLE bronze.source_files (
        source_file_id BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        source_name NVARCHAR(200) NOT NULL,
        source_url NVARCHAR(2048) NULL,
        file_name NVARCHAR(512) NOT NULL,
        file_version NVARCHAR(100) NULL,
        file_size_bytes BIGINT NULL,
        sha256_hex CHAR(64) NULL,
        recorded_row_count BIGINT NULL,
        recorded_column_count INT NULL,
        registered_at DATETIME2(3) NOT NULL CONSTRAINT DF_source_files_registered_at DEFAULT SYSUTCDATETIME(),
        verified_at DATETIME2(3) NULL,
        CONSTRAINT CK_source_files_size CHECK (file_size_bytes IS NULL OR file_size_bytes >= 0),
        CONSTRAINT CK_source_files_rows CHECK (recorded_row_count IS NULL OR recorded_row_count >= 0),
        CONSTRAINT CK_source_files_columns CHECK (recorded_column_count IS NULL OR recorded_column_count >= 0),
        CONSTRAINT CK_source_files_sha256 CHECK (sha256_hex IS NULL OR sha256_hex NOT LIKE '%[^0-9A-Fa-f]%')
    );
END;
GO

-- A batch may contain several files, so batch_id is deliberately not unique.
-- Each execution gets a new log row; an optional file reference traces its input.
IF OBJECT_ID(N'bronze.ingestion_log', N'U') IS NULL
BEGIN
    CREATE TABLE bronze.ingestion_log (
        ingestion_id BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        batch_id UNIQUEIDENTIFIER NOT NULL,
        source_name NVARCHAR(200) NOT NULL,
        source_file_id BIGINT NULL,
        target_table NVARCHAR(257) NOT NULL,
        started_at DATETIME2(3) NOT NULL,
        finished_at DATETIME2(3) NULL,
        rows_read BIGINT NULL,
        rows_loaded BIGINT NULL,
        status VARCHAR(20) NOT NULL,
        message NVARCHAR(2000) NULL,
        CONSTRAINT FK_ingestion_log_source_file FOREIGN KEY (source_file_id)
            REFERENCES bronze.source_files(source_file_id),
        CONSTRAINT CK_ingestion_log_rows_read CHECK (rows_read IS NULL OR rows_read >= 0),
        CONSTRAINT CK_ingestion_log_rows_loaded CHECK (rows_loaded IS NULL OR rows_loaded >= 0),
        CONSTRAINT CK_ingestion_log_time CHECK (finished_at IS NULL OR finished_at >= started_at),
        CONSTRAINT CK_ingestion_log_status CHECK (status IN ('RUNNING', 'SUCCESS', 'FAILED'))
    );
END;
GO

-- Keep each source's transformation history in its own log.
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

IF OBJECT_ID(N'silver.eb_fl579_transformation_log', N'U') IS NULL
BEGIN
    CREATE TABLE silver.eb_fl579_transformation_log (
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
        CONSTRAINT CK_eb_fl579_transformation_log_rows_read CHECK (rows_read IS NULL OR rows_read >= 0),
        CONSTRAINT CK_eb_fl579_transformation_log_rows_written CHECK (rows_written IS NULL OR rows_written >= 0),
        CONSTRAINT CK_eb_fl579_transformation_log_rows_rejected CHECK (rows_rejected IS NULL OR rows_rejected >= 0),
        CONSTRAINT CK_eb_fl579_transformation_log_time CHECK (finished_at IS NULL OR finished_at >= started_at),
        CONSTRAINT CK_eb_fl579_transformation_log_status CHECK (status IN ('RUNNING', 'SUCCESS', 'FAILED'))
    );
END;
GO

-- One row per quality check execution, including failures and warnings.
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

-- Verify the expected schemas and tables. A fresh setup has zero metadata rows.
SELECT name AS schema_name
FROM sys.schemas
WHERE name IN (N'bronze', N'silver', N'gold')
ORDER BY name;

SELECT SCHEMA_NAME(schema_id) AS schema_name, name AS table_name
FROM sys.tables
WHERE (SCHEMA_NAME(schema_id) = N'bronze' AND name IN (N'source_files', N'ingestion_log'))
   OR (SCHEMA_NAME(schema_id) = N'silver' AND name IN (N'ukhls_transformation_log', N'eb_fl579_transformation_log', N'data_quality_results'))
ORDER BY schema_name, table_name;

SELECT N'bronze.source_files' AS metadata_table, COUNT_BIG(*) AS row_count FROM bronze.source_files
UNION ALL SELECT N'bronze.ingestion_log', COUNT_BIG(*) FROM bronze.ingestion_log
UNION ALL SELECT N'silver.ukhls_transformation_log', COUNT_BIG(*) FROM silver.ukhls_transformation_log
UNION ALL SELECT N'silver.eb_fl579_transformation_log', COUNT_BIG(*) FROM silver.eb_fl579_transformation_log
UNION ALL SELECT N'silver.data_quality_results', COUNT_BIG(*) FROM silver.data_quality_results;
