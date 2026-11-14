-- ============================================================================
-- Bronze Layer Validation: UKHLS o_indresp (Partitioned Tables & View)
-- ============================================================================

SET NOCOUNT ON;

DECLARE @batch_id UNIQUEIDENTIFIER = NEWID();
DECLARE @target_table NVARCHAR(257) = N'bronze.ukhls_o_indresp_part1';
DECLARE @source_name NVARCHAR(200) = N'Understanding Society (UKHLS) Wave 15';

PRINT '=== 1. Source Inventory Check ===';
SELECT source_file_id, file_name, recorded_row_count, recorded_column_count, sha256_hex, registered_at, verified_at
FROM bronze.source_files
WHERE source_name = @source_name;

PRINT '=== 2. Partition Tables & View Status ===';
SELECT 
    t.name AS table_name,
    p.rows AS row_count
FROM sys.tables t
JOIN sys.partitions p ON t.object_id = p.object_id AND p.index_id IN (0,1)
WHERE t.name LIKE 'ukhls_o_indresp_part%'
ORDER BY t.name;

PRINT '=== 3. Ingestion Log Status ===';
SELECT TOP 5 ingestion_id, batch_id, started_at, finished_at, rows_read, rows_loaded, status, message
FROM bronze.ingestion_log
ORDER BY ingestion_id DESC;

PRINT '=== 4. Check View Definition ===';
SELECT TOP 10 [pidp], [o_dvage], [o_sex], [o_health], [o_jbstat]
FROM bronze.vw_ukhls_o_indresp_part1;
GO
