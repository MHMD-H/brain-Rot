USE [brain rot];
GO

CREATE OR ALTER PROCEDURE bronze.load_nature_bronze
    @base_path NVARCHAR(1000) = N'C:\Users\ENG_AHMED\source\repos\MHMD-H\brain-Rot\data\'
AS
BEGIN
    SET NOCOUNT ON;

    IF RIGHT(@base_path, 1) NOT IN (N'\', N'/')
        SET @base_path = @base_path + N'\';

    DECLARE @batch_id       UNIQUEIDENTIFIER = NEWID(),
            @started_at     DATETIME2(3),
            @finished_at    DATETIME2(3),
            @rows_loaded    BIGINT,
            @source_file_id BIGINT,
            @current_table  NVARCHAR(257),
            @full_file_path NVARCHAR(2000),
            @sql            NVARCHAR(MAX);

    BEGIN TRY
        -- 1. Load q.csv
        SET @started_at = SYSUTCDATETIME();
        SET @current_table = N'bronze.nature_q_raw';
        SELECT @source_file_id = source_file_id FROM bronze.source_files WHERE source_name = N'Nature_Cognitive' AND file_name = N'q.csv';
        SET @full_file_path = @base_path + N'q.csv';

        TRUNCATE TABLE bronze.nature_q_raw;
        SET @sql = N'BULK INSERT bronze.nature_q_raw FROM ' + QUOTENAME(@full_file_path, '''')
                 + N' WITH (FIRSTROW = 2, FIELDTERMINATOR = '','', ROWTERMINATOR = ''0x0a'', CODEPAGE = ''65001'', KEEPNULLS, TABLOCK);';
        EXEC sys.sp_executesql @sql;

        SELECT @rows_loaded = COUNT_BIG(*) FROM bronze.nature_q_raw;
        SET @finished_at = SYSUTCDATETIME();

        INSERT INTO bronze.ingestion_log (batch_id, source_name, source_file_id, target_table, started_at, finished_at, rows_read, rows_loaded, status, message)
        VALUES (@batch_id, N'Nature_Cognitive', @source_file_id, @current_table, @started_at, @finished_at, @rows_loaded, @rows_loaded, 'SUCCESS', N'Full-load Bronze landing: q.csv');

        UPDATE bronze.source_files SET verified_at = @finished_at WHERE source_file_id = @source_file_id AND recorded_row_count = @rows_loaded;

        -- 2. Load acc.csv
        SET @started_at = SYSUTCDATETIME();
        SET @current_table = N'bronze.nature_acc_raw';
        SELECT @source_file_id = source_file_id FROM bronze.source_files WHERE source_name = N'Nature_Cognitive' AND file_name = N'acc.csv';
        SET @full_file_path = @base_path + N'acc.csv';

        TRUNCATE TABLE bronze.nature_acc_raw;
        SET @sql = N'BULK INSERT bronze.nature_acc_raw FROM ' + QUOTENAME(@full_file_path, '''')
                 + N' WITH (FIRSTROW = 2, FIELDTERMINATOR = '','', ROWTERMINATOR = ''0x0a'', CODEPAGE = ''65001'', KEEPNULLS, TABLOCK);';
        EXEC sys.sp_executesql @sql;

        SELECT @rows_loaded = COUNT_BIG(*) FROM bronze.nature_acc_raw;
        SET @finished_at = SYSUTCDATETIME();

        INSERT INTO bronze.ingestion_log (batch_id, source_name, source_file_id, target_table, started_at, finished_at, rows_read, rows_loaded, status, message)
        VALUES (@batch_id, N'Nature_Cognitive', @source_file_id, @current_table, @started_at, @finished_at, @rows_loaded, @rows_loaded, 'SUCCESS', N'Full-load Bronze landing: acc.csv');

        UPDATE bronze.source_files SET verified_at = @finished_at WHERE source_file_id = @source_file_id AND recorded_row_count = @rows_loaded;

        -- 3. Load ddm.csv
        SET @started_at = SYSUTCDATETIME();
        SET @current_table = N'bronze.nature_ddm_raw';
        SELECT @source_file_id = source_file_id FROM bronze.source_files WHERE source_name = N'Nature_Cognitive' AND file_name = N'ddm.csv';
        SET @full_file_path = @base_path + N'ddm.csv';

        TRUNCATE TABLE bronze.nature_ddm_raw;
        SET @sql = N'BULK INSERT bronze.nature_ddm_raw FROM ' + QUOTENAME(@full_file_path, '''')
                 + N' WITH (FIRSTROW = 2, FIELDTERMINATOR = '','', ROWTERMINATOR = ''0x0a'', CODEPAGE = ''65001'', KEEPNULLS, TABLOCK);';
        EXEC sys.sp_executesql @sql;

        SELECT @rows_loaded = COUNT_BIG(*) FROM bronze.nature_ddm_raw;
        SET @finished_at = SYSUTCDATETIME();

        INSERT INTO bronze.ingestion_log (batch_id, source_name, source_file_id, target_table, started_at, finished_at, rows_read, rows_loaded, status, message)
        VALUES (@batch_id, N'Nature_Cognitive', @source_file_id, @current_table, @started_at, @finished_at, @rows_loaded, @rows_loaded, 'SUCCESS', N'Full-load Bronze landing: ddm.csv');

        UPDATE bronze.source_files SET verified_at = @finished_at WHERE source_file_id = @source_file_id AND recorded_row_count = @rows_loaded;

        -- 4. Load rt.csv
        SET @started_at = SYSUTCDATETIME();
        SET @current_table = N'bronze.nature_rt_raw';
        SELECT @source_file_id = source_file_id FROM bronze.source_files WHERE source_name = N'Nature_Cognitive' AND file_name = N'rt.csv';
        SET @full_file_path = @base_path + N'rt.csv';

        TRUNCATE TABLE bronze.nature_rt_raw;
        SET @sql = N'BULK INSERT bronze.nature_rt_raw FROM ' + QUOTENAME(@full_file_path, '''')
                 + N' WITH (FIRSTROW = 2, FIELDTERMINATOR = '','', ROWTERMINATOR = ''0x0a'', CODEPAGE = ''65001'', KEEPNULLS, TABLOCK);';
        EXEC sys.sp_executesql @sql;

        SELECT @rows_loaded = COUNT_BIG(*) FROM bronze.nature_rt_raw;
        SET @finished_at = SYSUTCDATETIME();

        INSERT INTO bronze.ingestion_log (batch_id, source_name, source_file_id, target_table, started_at, finished_at, rows_read, rows_loaded, status, message)
        VALUES (@batch_id, N'Nature_Cognitive', @source_file_id, @current_table, @started_at, @finished_at, @rows_loaded, @rows_loaded, 'SUCCESS', N'Full-load Bronze landing: rt.csv');

        UPDATE bronze.source_files SET verified_at = @finished_at WHERE source_file_id = @source_file_id AND recorded_row_count = @rows_loaded;

        -- 5. Load mendeley_data.csv.csv
        SET @started_at = SYSUTCDATETIME();
        SET @current_table = N'bronze.nature_mendeley_raw';
        SELECT @source_file_id = source_file_id FROM bronze.source_files WHERE source_name = N'Nature_Cognitive' AND file_name = N'mendeley_data.csv.csv';
        SET @full_file_path = @base_path + N'mendeley_data.csv.csv';

        TRUNCATE TABLE bronze.nature_mendeley_raw;
        SET @sql = N'BULK INSERT bronze.nature_mendeley_raw FROM ' + QUOTENAME(@full_file_path, '''')
                 + N' WITH (FIRSTROW = 2, FIELDTERMINATOR = '','', ROWTERMINATOR = ''0x0d0a'', CODEPAGE = ''65001'', KEEPNULLS, TABLOCK);';
        EXEC sys.sp_executesql @sql;

        SELECT @rows_loaded = COUNT_BIG(*) FROM bronze.nature_mendeley_raw;
        SET @finished_at = SYSUTCDATETIME();

        INSERT INTO bronze.ingestion_log (batch_id, source_name, source_file_id, target_table, started_at, finished_at, rows_read, rows_loaded, status, message)
        VALUES (@batch_id, N'Nature_Cognitive', @source_file_id, @current_table, @started_at, @finished_at, @rows_loaded, @rows_loaded, 'SUCCESS', N'Full-load Bronze landing: mendeley_data.csv.csv');

        UPDATE bronze.source_files SET verified_at = @finished_at WHERE source_file_id = @source_file_id AND recorded_row_count = @rows_loaded;
    END TRY
    BEGIN CATCH
        INSERT INTO bronze.ingestion_log (batch_id, source_name, source_file_id, target_table, started_at, finished_at, rows_read, rows_loaded, status, message)
        VALUES (@batch_id, N'Nature_Cognitive', @source_file_id, COALESCE(@current_table, N'UNKNOWN'), COALESCE(@started_at, SYSUTCDATETIME()), SYSUTCDATETIME(), NULL, NULL, 'FAILED', ERROR_MESSAGE());
        THROW;
    END CATCH
END;
GO

EXEC bronze.load_nature_bronze;
EXEC bronze.load_nature_bronze;
GO

SELECT 
    sf.file_name,
    sf.file_version,
    sf.sha256_hex,
    sf.recorded_row_count AS expected_rows,
    actual.loaded_rows,
    CASE WHEN sf.recorded_row_count = actual.loaded_rows THEN 'MATCH' ELSE 'MISMATCH' END AS result,
    sf.verified_at
FROM bronze.source_files sf
JOIN (
    SELECT N'q.csv' AS file_name, COUNT_BIG(*) AS loaded_rows FROM bronze.nature_q_raw
    UNION ALL SELECT N'acc.csv', COUNT_BIG(*) FROM bronze.nature_acc_raw
    UNION ALL SELECT N'ddm.csv', COUNT_BIG(*) FROM bronze.nature_ddm_raw
    UNION ALL SELECT N'rt.csv',  COUNT_BIG(*) FROM bronze.nature_rt_raw
    UNION ALL SELECT N'mendeley_data.csv.csv', COUNT_BIG(*) FROM bronze.nature_mendeley_raw
) actual ON sf.file_name = actual.file_name
WHERE sf.source_name = N'Nature_Cognitive'
ORDER BY sf.source_file_id;

SELECT 
    l.ingestion_id,
    l.batch_id,
    l.source_name,
    sf.file_name,
    l.target_table,
    l.rows_loaded,
    DATEDIFF(MILLISECOND, l.started_at, l.finished_at) AS duration_ms,
    l.status,
    l.message
FROM bronze.ingestion_log l
LEFT JOIN bronze.source_files sf ON l.source_file_id = sf.source_file_id
WHERE l.source_name = N'Nature_Cognitive'
ORDER BY l.ingestion_id DESC;