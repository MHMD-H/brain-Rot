-- ============================================================================
-- Bronze Ingestion Script: UKHLS Wave 15 (o_indresp.csv)
-- Pattern: Real BULK INSERT into 4 Partition Tables (<1024 cols)
-- Logs to: bronze.source_files, bronze.ingestion_log
-- ============================================================================

SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @batch_id UNIQUEIDENTIFIER = NEWID();
DECLARE @source_name NVARCHAR(200) = N'Understanding Society (UKHLS) Wave 15';
DECLARE @file_name NVARCHAR(512) = N'o_indresp.csv';
DECLARE @file_version NVARCHAR(100) = N'Wave 15 (o_)';
DECLARE @file_size_bytes BIGINT = 146998035;
DECLARE @sha256_hex CHAR(64) = '456bd404d2e2ed0dd597c5ee028883ef800f09fb9c69f824aa6e875e632cc0bc';
DECLARE @source_row_count BIGINT = 14868;
DECLARE @column_count INT = 3483;
DECLARE @target_table NVARCHAR(257) = N'bronze.ukhls_o_indresp_part1..4';

DECLARE @source_file_id BIGINT;
DECLARE @ingestion_id BIGINT;
DECLARE @started_at DATETIME2(3) = SYSUTCDATETIME();

SELECT @source_file_id = source_file_id
FROM bronze.source_files
WHERE file_name = @file_name AND source_name = @source_name;

IF @source_file_id IS NULL
BEGIN
    INSERT INTO bronze.source_files
    (
        source_name, file_name, file_version, file_size_bytes,
        sha256_hex, recorded_row_count, recorded_column_count,
        registered_at, verified_at
    )
    VALUES
    (
        @source_name, @file_name, @file_version, @file_size_bytes,
        @sha256_hex, @source_row_count, @column_count,
        @started_at, @started_at
    );
    SET @source_file_id = SCOPE_IDENTITY();
END
ELSE
BEGIN
    UPDATE bronze.source_files
    SET verified_at = @started_at,
        sha256_hex = @sha256_hex,
        recorded_row_count = @source_row_count
    WHERE source_file_id = @source_file_id;
END;

INSERT INTO bronze.ingestion_log
(
    batch_id, source_name, source_file_id, target_table,
    started_at, status, message
)
VALUES
(
    @batch_id, @source_name, @source_file_id, @target_table,
    @started_at, 'RUNNING', N'Executing partitioned BULK INSERT load.'
);
SET @ingestion_id = SCOPE_IDENTITY();

BEGIN TRY
    BEGIN TRANSACTION;

    -- 1. Truncate previous data in all 4 partition tables
    TRUNCATE TABLE bronze.ukhls_o_indresp_part1;
    TRUNCATE TABLE bronze.ukhls_o_indresp_part2;
    TRUNCATE TABLE bronze.ukhls_o_indresp_part3;
    TRUNCATE TABLE bronze.ukhls_o_indresp_part4;

    -- 2. BULK INSERT Part 1 (Cols 1..900)
    BULK INSERT bronze.ukhls_o_indresp_part1
    FROM 'C:\Users\Mohamed\Downloads\brain-Rot-Phase1-UKHLS\data_parts\o_indresp_part1.csv'
    WITH (
        FIELDTERMINATOR = ';',
        ROWTERMINATOR   = '\n',
        FIRSTROW        = 1,
        CODEPAGE        = '65001',
        TABLOCK,
        MAXERRORS       = 0
    );

    -- 3. BULK INSERT Part 2 (pidp + Cols 901..1800)
    BULK INSERT bronze.ukhls_o_indresp_part2
    FROM 'C:\Users\Mohamed\Downloads\brain-Rot-Phase1-UKHLS\data_parts\o_indresp_part2.csv'
    WITH (
        FIELDTERMINATOR = ';',
        ROWTERMINATOR   = '\n',
        FIRSTROW        = 1,
        CODEPAGE        = '65001',
        TABLOCK,
        MAXERRORS       = 0
    );

    -- 4. BULK INSERT Part 3 (pidp + Cols 1801..2700)
    BULK INSERT bronze.ukhls_o_indresp_part3
    FROM 'C:\Users\Mohamed\Downloads\brain-Rot-Phase1-UKHLS\data_parts\o_indresp_part3.csv'
    WITH (
        FIELDTERMINATOR = ';',
        ROWTERMINATOR   = '\n',
        FIRSTROW        = 1,
        CODEPAGE        = '65001',
        TABLOCK,
        MAXERRORS       = 0
    );

    -- 5. BULK INSERT Part 4 (pidp + Cols 2701..3483)
    BULK INSERT bronze.ukhls_o_indresp_part4
    FROM 'C:\Users\Mohamed\Downloads\brain-Rot-Phase1-UKHLS\data_parts\o_indresp_part4.csv'
    WITH (
        FIELDTERMINATOR = ';',
        ROWTERMINATOR   = '\n',
        FIRSTROW        = 1,
        CODEPAGE        = '65001',
        TABLOCK,
        MAXERRORS       = 0
    );

    COMMIT TRANSACTION;

    DECLARE @rows_loaded BIGINT;
    SELECT @rows_loaded = COUNT_BIG(*) FROM bronze.ukhls_o_indresp_part1;

    UPDATE bronze.ingestion_log
    SET finished_at = SYSUTCDATETIME(),
        rows_read = @source_row_count,
        rows_loaded = @rows_loaded,
        status = 'SUCCESS',
        message = CONCAT('Loaded ', @rows_loaded, ' rows across all 4 partition tables.')
    WHERE ingestion_id = @ingestion_id;

    PRINT 'Load Success. Rows: ' + CAST(@rows_loaded AS VARCHAR(30));

END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;

    DECLARE @err NVARCHAR(2000) = ERROR_MESSAGE();

    UPDATE bronze.ingestion_log
    SET finished_at = SYSUTCDATETIME(),
        status = 'FAILED',
        message = @err
    WHERE ingestion_id = @ingestion_id;

    PRINT 'Load Failed: ' + @err;
    THROW;
END CATCH;
GO
