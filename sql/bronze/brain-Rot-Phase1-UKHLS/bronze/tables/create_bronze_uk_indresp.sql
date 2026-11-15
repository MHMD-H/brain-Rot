-- ============================================================================
-- Bronze Table Definition: UKHLS Wave 15 (Single-Column Raw Text Pattern)
-- Target Database: BrainRot_DWH
-- Object: bronze.uk_indresp_raw & bronze.v_uk_indresp_load
-- ============================================================================

USE BrainRot_DWH;
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'bronze')
    EXEC('CREATE SCHEMA bronze');
GO

IF OBJECT_ID('bronze.v_uk_indresp_load', 'V') IS NOT NULL
    DROP VIEW bronze.v_uk_indresp_load;
GO

IF OBJECT_ID('bronze.uk_indresp_raw', 'U') IS NOT NULL
    DROP TABLE bronze.uk_indresp_raw;
GO

-- 1. Create table for raw lines
CREATE TABLE bronze.uk_indresp_raw (
    row_id      INT IDENTITY(1,1) PRIMARY KEY,
    raw_line    NVARCHAR(MAX) NOT NULL,
    source_file NVARCHAR(260) NOT NULL DEFAULT 'o_indresp.csv',
    load_dttm   DATETIME2     NOT NULL DEFAULT SYSDATETIME()
);
GO

-- 2. Create view required for BULK INSERT
CREATE VIEW bronze.v_uk_indresp_load AS
SELECT raw_line FROM bronze.uk_indresp_raw;
GO

-- 3. Ensure shared warehouse infrastructure tables exist (Logging & Source Inventory)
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

PRINT 'Successfully created bronze.uk_indresp_raw, bronze.v_uk_indresp_load, and bronze.ingestion_log.';
GO
