-- ============================================================================
-- Bronze Loading Script: UKHLS Wave 15 (Single-Column Raw Text Pattern)
-- Target Database: [main-db]
-- Source File: pass @file_path pointing to an SQL Server-accessible o_indresp.csv
-- ============================================================================

USE [main-db] ;
GO

CREATE OR ALTER PROCEDURE bronze.load_uk_indresp
    @file_path NVARCHAR(500) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    IF NULLIF(@file_path, N'') IS NULL
        THROW 50001, 'Pass a SQL Server accessible @file_path for o_indresp.csv.', 1;
    DECLARE @start DATETIME2 = SYSDATETIME();
    DECLARE @rows BIGINT;
    DECLARE @batch_id UNIQUEIDENTIFIER = NEWID();

    BEGIN TRY
        TRUNCATE TABLE bronze.uk_indresp_raw;

        -- BULK INSERT using vertical tab 0x0b to capture the whole row in raw_line
        DECLARE @bulk_sql NVARCHAR(MAX) = N'
        BULK INSERT bronze.v_uk_indresp_load
        FROM ''' + REPLACE(@file_path, '''', '''''') + N'''
        WITH (
            FIRSTROW = 1,
            FIELDTERMINATOR = ''0x0b'',
            ROWTERMINATOR = ''0x0a'',
            CODEPAGE = ''65001'',
            TABLOCK
        );';
        EXEC sp_executesql @bulk_sql;

        SELECT @rows = COUNT_BIG(*) FROM bronze.uk_indresp_raw;

        -- Integration with warehouse ingestion_log
        IF OBJECT_ID('bronze.ingestion_log', 'U') IS NOT NULL
        BEGIN
            INSERT INTO bronze.ingestion_log 
            (batch_id, source_name, target_table, started_at, finished_at, rows_read, rows_loaded, status, message)
            VALUES 
            (@batch_id, N'Understanding Society (UKHLS) Wave 15', N'bronze.uk_indresp_raw', @start, SYSDATETIME(), @rows, @rows, 'SUCCESS', CONCAT(N'Loaded ', @rows, N' raw lines successfully.'));
        END;

        PRINT '===================================================';
        PRINT 'Loaded rows: ' + CAST(@rows AS VARCHAR(20))
            + ' | seconds: ' + CAST(DATEDIFF(SECOND, @start, SYSDATETIME()) AS VARCHAR(10));
        PRINT '===================================================';
    END TRY
    BEGIN CATCH
        IF OBJECT_ID('bronze.ingestion_log', 'U') IS NOT NULL
        BEGIN
            INSERT INTO bronze.ingestion_log 
            (batch_id, source_name, target_table, started_at, finished_at, status, message)
            VALUES 
            (@batch_id, N'Understanding Society (UKHLS) Wave 15', N'bronze.uk_indresp_raw', @start, SYSDATETIME(), 'FAILED', ERROR_MESSAGE());
        END;
        PRINT 'Bronze load FAILED: ' + ERROR_MESSAGE();
        THROW;
    END CATCH
END;
GO

-- Execute the loading procedure
EXEC bronze.load_uk_indresp @file_path = N'C:\Users\moham_f78sqay\Desktop\converted\o_indresp.csv';
GO
