

USE dm_project_dw;
GO


SELECT 
    'Youths Sample' AS dataset_name,
    'ZA9166_youths_v1-0-0.csv' AS file_name_and_version,
    COUNT_BIG(*) AS actual_loaded_rows
FROM bronze.eb_fl579_youths
UNION ALL
SELECT 
    'Parents Sample',
    'ZA9166_parents_v1-0-0.csv',
    COUNT_BIG(*)
FROM bronze.eb_fl579_parents;
GO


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
FROM audit.load_log
ORDER BY load_id DESC;
GO


SELECT 
    'Youths Blanks Profile' as profile_type,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN NULLIF(TRIM(uniqid), '') IS NULL THEN 1 ELSE 0 END) AS blank_uniqid,
    SUM(CASE WHEN NULLIF(TRIM(country), '') IS NULL THEN 1 ELSE 0 END) AS blank_country,
    SUM(CASE WHEN NULLIF(TRIM(version), '') IS NULL THEN 1 ELSE 0 END) AS blank_version
FROM bronze.eb_fl579_youths;
GO


SELECT 
    country, 
    COUNT(*) AS frequency_count
FROM bronze.eb_fl579_youths
GROUP BY country
ORDER BY frequency_count DESC;
GO


