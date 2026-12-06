USE [main-db];
GO

-- Run in the database selected by each team member, after table_eb_fl579.sql.
-- Supply paths visible to the SQL Server service account. SQL Server reads
-- the paths, not SSMS. This script stops until both paths are supplied.
-- Verified source format for both files: UTF-8 without BOM, comma delimiter,
-- double-quote CSV quoting, CRLF rows, one header row, data starting at row 2.
DECLARE @YouthCsvPath NVARCHAR(4000) = N'C:\Users\moham_f78sqay\Desktop\converted\ZA9166_youths_v1-0-0.csv';

DECLARE @ParentCsvPath NVARCHAR(4000) = N'C:\Users\moham_f78sqay\Desktop\converted\ZA9166_parents_v1-0-0.csv';

IF NULLIF(@YouthCsvPath, N'') IS NULL OR NULLIF(@ParentCsvPath, N'') IS NULL
    THROW 50002, 'Set both CSV paths before loading.', 1;

IF LEN(@YouthCsvPath) > 255 OR LEN(@ParentCsvPath) > 255
    THROW 50004, 'CSV path exceeds the load_log.file_name column length (255).', 1;

DECLARE @Batch UNIQUEIDENTIFIER = NEWID();
DECLARE @Start DATETIME2;
DECLARE @Rows BIGINT;
DECLARE @Sql NVARCHAR(MAX);

-- Youths: a failed insert rolls the table back to its prior contents.
BEGIN TRY
    SET @Start = SYSDATETIME();
    BEGIN TRANSACTION;
    TRUNCATE TABLE bronze.eb_fl579_youths;
    SET @Sql = N'BULK INSERT bronze.eb_fl579_youths FROM '''
        + REPLACE(@YouthCsvPath, N'''', N'''''')
        + N''' WITH (FORMAT = ''CSV'', FIRSTROW = 2, CODEPAGE = ''65001'', '
        + N'FIELDTERMINATOR = '','', FIELDQUOTE = ''"'', '
        + N'ROWTERMINATOR = ''0x0d0a'', KEEPNULLS, TABLOCK);';
    EXEC sys.sp_executesql @Sql;
    SELECT @Rows = COUNT_BIG(*) FROM bronze.eb_fl579_youths;
    COMMIT TRANSACTION;
    INSERT INTO bronze.load_log
        (batch_id, source_name, target_table, file_name, start_time, end_time, rows_loaded, status, message)
    VALUES (@Batch, 'Eurobarometer_FL579', 'bronze.eb_fl579_youths', @YouthCsvPath,
            @Start, SYSDATETIME(), @Rows, 'SUCCESS', 'Full-load Bronze youths');
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    INSERT INTO bronze.load_log
        (batch_id, source_name, target_table, file_name, start_time, end_time, rows_loaded, status, message)
    VALUES (@Batch, 'Eurobarometer_FL579', 'bronze.eb_fl579_youths', @YouthCsvPath,
            @Start, SYSDATETIME(), NULL, 'FAILED', ERROR_MESSAGE());
    THROW;
END CATCH;

-- Parents are loaded independently; no parent-to-youth join is made.
BEGIN TRY
    SET @Start = SYSDATETIME();
    BEGIN TRANSACTION;
    TRUNCATE TABLE bronze.eb_fl579_parents;
    SET @Sql = N'BULK INSERT bronze.eb_fl579_parents FROM '''
        + REPLACE(@ParentCsvPath, N'''', N'''''')
        + N''' WITH (FORMAT = ''CSV'', FIRSTROW = 2, CODEPAGE = ''65001'', '
        + N'FIELDTERMINATOR = '','', FIELDQUOTE = ''"'', '
        + N'ROWTERMINATOR = ''0x0d0a'', KEEPNULLS, TABLOCK);';
    EXEC sys.sp_executesql @Sql;
    SELECT @Rows = COUNT_BIG(*) FROM bronze.eb_fl579_parents;
    COMMIT TRANSACTION;
    INSERT INTO bronze.load_log
        (batch_id, source_name, target_table, file_name, start_time, end_time, rows_loaded, status, message)
    VALUES (@Batch, 'Eurobarometer_FL579', 'bronze.eb_fl579_parents', @ParentCsvPath,
            @Start, SYSDATETIME(), @Rows, 'SUCCESS', 'Full-load Bronze parents');
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    INSERT INTO bronze.load_log
        (batch_id, source_name, target_table, file_name, start_time, end_time, rows_loaded, status, message)
    VALUES (@Batch, 'Eurobarometer_FL579', 'bronze.eb_fl579_parents', @ParentCsvPath,
            @Start, SYSDATETIME(), NULL, 'FAILED', ERROR_MESSAGE());
    THROW;
END CATCH;
