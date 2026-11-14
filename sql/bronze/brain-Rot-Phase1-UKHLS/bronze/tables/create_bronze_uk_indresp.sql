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

PRINT 'Successfully created bronze.uk_indresp_raw and bronze.v_uk_indresp_load.';
GO
