USE [main-db];
GO

-- Read-only profiling for FL579 before any Silver transformation.
-- Run in the locally selected database after loading the two CSV files.
-- Source counts exclude the one header row in each CSV.
DECLARE @ExpectedYouthRows BIGINT = 26297;
DECLARE @ExpectedParentRows BIGINT = 12737;

SELECT
    'Youths Sample' AS dataset_name,
    'ZA9166_youths_v1-0-0.csv' AS file_name_and_version,
    @ExpectedYouthRows AS csv_source_rows,
    COUNT_BIG(*) AS actual_loaded_rows,
    CASE WHEN COUNT_BIG(*) = @ExpectedYouthRows THEN 'PASS' ELSE 'FAIL' END AS row_count_check
FROM bronze.eb_fl579_youths
UNION ALL
SELECT
    'Parents Sample',
    'ZA9166_parents_v1-0-0.csv',
    @ExpectedParentRows,
    COUNT_BIG(*),
    CASE WHEN COUNT_BIG(*) = @ExpectedParentRows THEN 'PASS' ELSE 'FAIL' END
FROM bronze.eb_fl579_parents;
GO

-- Existing last-ten-loads query (pointed to the current log table).
SELECT TOP 10
    load_id,
    batch_id,
    source_name,
    target_table,
    file_name,
    file_checksum,
    start_time,
    end_time,
    rows_loaded,
    status,
    message
FROM bronze.load_log
ORDER BY load_id DESC;
GO

-- Check the latest logged batch outcome and its start/end times for each sample.
WITH latest_load AS (
    SELECT batch_id, target_table, start_time, end_time, rows_loaded, status,
           ROW_NUMBER() OVER (PARTITION BY target_table ORDER BY load_id DESC) AS rn
    FROM bronze.load_log
    WHERE target_table IN ('bronze.eb_fl579_youths', 'bronze.eb_fl579_parents')
)
SELECT target_table, batch_id, start_time, end_time, rows_loaded, status,
       CASE WHEN status = 'SUCCESS' AND end_time IS NOT NULL
                  AND end_time >= start_time
                  AND rows_loaded = CASE target_table
                        WHEN 'bronze.eb_fl579_youths' THEN 26297
                        WHEN 'bronze.eb_fl579_parents' THEN 12737 END
            THEN 'PASS' ELSE 'FAIL' END AS latest_load_check
FROM latest_load
WHERE rn = 1;
GO

-- Existing youth blank checks, with serialid and a matching parent profile.
SELECT
    'Youths Blanks Profile' AS profile_type,
    COUNT_BIG(*) AS total_rows,
    SUM(CASE WHEN NULLIF(LTRIM(RTRIM(uniqid)), '') IS NULL THEN 1 ELSE 0 END) AS blank_uniqid,
    SUM(CASE WHEN NULLIF(LTRIM(RTRIM(serialid)), '') IS NULL THEN 1 ELSE 0 END) AS blank_serialid,
    SUM(CASE WHEN NULLIF(LTRIM(RTRIM(country)), '') IS NULL THEN 1 ELSE 0 END) AS blank_country,
    SUM(CASE WHEN NULLIF(LTRIM(RTRIM(version)), '') IS NULL THEN 1 ELSE 0 END) AS blank_version
FROM bronze.eb_fl579_youths
UNION ALL
SELECT
    'Parents Blanks Profile',
    COUNT_BIG(*),
    SUM(CASE WHEN NULLIF(LTRIM(RTRIM(uniqid)), '') IS NULL THEN 1 ELSE 0 END),
    SUM(CASE WHEN NULLIF(LTRIM(RTRIM(serialid)), '') IS NULL THEN 1 ELSE 0 END),
    SUM(CASE WHEN NULLIF(LTRIM(RTRIM(country)), '') IS NULL THEN 1 ELSE 0 END),
    SUM(CASE WHEN NULLIF(LTRIM(RTRIM(version)), '') IS NULL THEN 1 ELSE 0 END)
FROM bronze.eb_fl579_parents;
GO

-- Duplicate excess rows for each source-local ID. Zero means unique.
-- Blanks are checked above and excluded here; the samples are never joined.
SELECT 'Youths Sample' AS dataset_name,
       COUNT_BIG(NULLIF(LTRIM(RTRIM(uniqid)), ''))
           - COUNT(DISTINCT NULLIF(LTRIM(RTRIM(uniqid)), '')) AS duplicate_uniqid_extra_rows,
       COUNT_BIG(NULLIF(LTRIM(RTRIM(serialid)), ''))
           - COUNT(DISTINCT NULLIF(LTRIM(RTRIM(serialid)), '')) AS duplicate_serialid_extra_rows
FROM bronze.eb_fl579_youths
UNION ALL
SELECT 'Parents Sample',
       COUNT_BIG(NULLIF(LTRIM(RTRIM(uniqid)), ''))
           - COUNT(DISTINCT NULLIF(LTRIM(RTRIM(uniqid)), '')),
       COUNT_BIG(NULLIF(LTRIM(RTRIM(serialid)), ''))
           - COUNT(DISTINCT NULLIF(LTRIM(RTRIM(serialid)), ''))
FROM bronze.eb_fl579_parents;
GO

-- Existing youth country-frequency profile.
SELECT
    country,
    COUNT(*) AS frequency_count
FROM bronze.eb_fl579_youths
GROUP BY country
ORDER BY frequency_count DESC;
GO
