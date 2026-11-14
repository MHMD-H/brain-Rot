-- ============================================================================
-- Bronze Validation Script: UKHLS Wave 15 (Single-Column Raw Text Pattern)
-- Target Database: BrainRot_DWH
-- ============================================================================

USE BrainRot_DWH;
GO

PRINT '===================================================';
PRINT '1. Row Count Validation (Expected: 14,870 lines)';
PRINT '===================================================';
SELECT COUNT(*) AS total_rows_including_header 
FROM bronze.uk_indresp_raw;

PRINT '===================================================';
PRINT '2. Column Count Validation via Delimiter (Expected: 3,483)';
PRINT '===================================================';
SELECT row_id,
       LEN(raw_line) - LEN(REPLACE(raw_line, ';', '')) + 1 AS column_count
FROM bronze.uk_indresp_raw 
WHERE row_id = 1;

PRINT '===================================================';
PRINT '3. Data Preview (Top 5 rows)';
PRINT '===================================================';
SELECT TOP 5 row_id, LEFT(raw_line, 120) AS preview, source_file, load_dttm
FROM bronze.uk_indresp_raw 
ORDER BY row_id;

PRINT '===================================================';
PRINT '4. Ingestion Log Verification';
PRINT '===================================================';
SELECT TOP 3 ingestion_id, batch_id, source_name, target_table, rows_loaded, status, started_at, finished_at
FROM bronze.ingestion_log
ORDER BY ingestion_id DESC;
GO
