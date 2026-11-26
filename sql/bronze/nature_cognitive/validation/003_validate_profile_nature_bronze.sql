USE [db_nuture];
GO

-- 1. Profile Blanks & Distinct Values Across Nature Cognitive Columns
SELECT 'nature_mendeley_raw.ID' AS column_name, COUNT(*) AS total_rows,
       SUM(CASE WHEN NULLIF(LTRIM(RTRIM(ID)), '') IS NULL THEN 1 ELSE 0 END) AS blanks,
       COUNT(DISTINCT NULLIF(LTRIM(RTRIM(ID)), '')) AS distinct_values
FROM bronze.nature_mendeley_raw
UNION ALL
SELECT 'nature_mendeley_raw.Age', COUNT(*),
       SUM(CASE WHEN NULLIF(LTRIM(RTRIM(Age)), '') IS NULL THEN 1 ELSE 0 END),
       COUNT(DISTINCT NULLIF(LTRIM(RTRIM(Age)), ''))
FROM bronze.nature_mendeley_raw
UNION ALL
SELECT 'nature_mendeley_raw.VideoGames', COUNT(*),
       SUM(CASE WHEN NULLIF(LTRIM(RTRIM(VideoGames)), '') IS NULL THEN 1 ELSE 0 END),
       COUNT(DISTINCT NULLIF(LTRIM(RTRIM(VideoGames)), ''))
FROM bronze.nature_mendeley_raw
UNION ALL
SELECT 'nature_q_raw.folder_id', COUNT(*),
       SUM(CASE WHEN NULLIF(LTRIM(RTRIM(folder_id)), '') IS NULL THEN 1 ELSE 0 END),
       COUNT(DISTINCT NULLIF(LTRIM(RTRIM(folder_id)), ''))
FROM bronze.nature_q_raw
UNION ALL
SELECT 'nature_acc_raw.accuracy', COUNT(*),
       SUM(CASE WHEN NULLIF(LTRIM(RTRIM(accuracy)), '') IS NULL THEN 1 ELSE 0 END),
       COUNT(DISTINCT NULLIF(LTRIM(RTRIM(accuracy)), ''))
FROM bronze.nature_acc_raw
UNION ALL
SELECT 'nature_ddm_raw.drift', COUNT(*),
       SUM(CASE WHEN NULLIF(LTRIM(RTRIM(drift)), '') IS NULL THEN 1 ELSE 0 END),
       COUNT(DISTINCT NULLIF(LTRIM(RTRIM(drift)), ''))
FROM bronze.nature_ddm_raw
UNION ALL
SELECT 'nature_rt_raw.rt', COUNT(*),
       SUM(CASE WHEN NULLIF(LTRIM(RTRIM(rt)), '') IS NULL THEN 1 ELSE 0 END),
       COUNT(DISTINCT NULLIF(LTRIM(RTRIM(rt)), ''))
FROM bronze.nature_rt_raw;

-- 2. Duplicate Key & Repeated Row Checks
SELECT 'nature_mendeley_raw (ID)' AS check_target, COUNT(*) AS duplicate_key_groups
FROM (SELECT ID FROM bronze.nature_mendeley_raw GROUP BY ID HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'nature_q_raw (folder_id)', COUNT(*)
FROM (SELECT folder_id FROM bronze.nature_q_raw GROUP BY folder_id HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'nature_acc_raw (folder_id, task, measure)', COUNT(*)
FROM (SELECT folder_id, task, measure FROM bronze.nature_acc_raw GROUP BY folder_id, task, measure HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'nature_ddm_raw (folder_id, task, measure)', COUNT(*)
FROM (SELECT folder_id, task, measure FROM bronze.nature_ddm_raw GROUP BY folder_id, task, measure HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'nature_rt_raw (identical trial row combinations)', COUNT(*)
FROM (
    SELECT folder_id, task, interrupt, measure, stimulus, success, correct, rt
    FROM bronze.nature_rt_raw
    GROUP BY folder_id, task, interrupt, measure, stimulus, success, correct, rt
    HAVING COUNT(*) > 1
) d;

-- 3. Code & Category Distributions
SELECT 'mendeley.Gender' AS attribute, Gender AS code_value, COUNT(*) AS row_count
FROM bronze.nature_mendeley_raw GROUP BY Gender
UNION ALL
SELECT 'mendeley.CRT_Intuitive', CRT_Intuitive, COUNT(*)
FROM bronze.nature_mendeley_raw GROUP BY CRT_Intuitive
UNION ALL
SELECT 'q.interrupt', interrupt, COUNT(*)
FROM bronze.nature_q_raw GROUP BY interrupt
UNION ALL
SELECT 'acc.task_x_measure', CONCAT(task, ' - ', measure), COUNT(*)
FROM bronze.nature_acc_raw GROUP BY task, measure
UNION ALL
SELECT 'rt.measure', measure, COUNT(*)
FROM bronze.nature_rt_raw GROUP BY measure
UNION ALL
SELECT 'rt.success_x_correct', CONCAT('success=', success, ', correct=', correct), COUNT(*)
FROM bronze.nature_rt_raw GROUP BY success, correct
ORDER BY attribute, row_count DESC;

-- 4. Verify Documented Participant Identifiers & Reconcile Counts Across Source Files
SELECT 'acc_raw without q_raw participant' AS orphan_check, COUNT(*) AS orphan_rows
FROM bronze.nature_acc_raw a LEFT JOIN bronze.nature_q_raw q ON a.folder_id = q.folder_id WHERE q.folder_id IS NULL
UNION ALL
SELECT 'ddm_raw without q_raw participant', COUNT(*)
FROM bronze.nature_ddm_raw d LEFT JOIN bronze.nature_q_raw q ON d.folder_id = q.folder_id WHERE q.folder_id IS NULL
UNION ALL
SELECT 'rt_raw without q_raw participant', COUNT(*)
FROM bronze.nature_rt_raw r LEFT JOIN bronze.nature_q_raw q ON r.folder_id = q.folder_id WHERE q.folder_id IS NULL
UNION ALL
SELECT 'acc_raw vs ddm_raw session mismatch', COUNT(*)
FROM bronze.nature_acc_raw a FULL OUTER JOIN bronze.nature_ddm_raw d
  ON a.folder_id = d.folder_id AND a.task = d.task AND a.measure = d.measure
WHERE a.folder_id IS NULL OR d.folder_id IS NULL;

-- 5. Raw Observations & Domain Anomalies (Record Only — Do Not Modify in Bronze)
SELECT ID, Age, Gender, [Social media], TV, VideoGames
FROM bronze.nature_mendeley_raw
WHERE NULLIF(LTRIM(RTRIM(Age)), '') IS NULL
   OR NULLIF(LTRIM(RTRIM(VideoGames)), '') IS NULL;

SELECT 
    SUM(CASE WHEN ID LIKE 'R_%' THEN 1 ELSE 0 END) AS qualtrics_R_ids,
    SUM(CASE WHEN ID NOT LIKE 'R_%' THEN 1 ELSE 0 END) AS numeric_ids,
    SUM(CASE WHEN TRY_CAST(RSPAN AS DECIMAL(10,4)) > 1.0 THEN 1 ELSE 0 END) AS rspan_above_1_count,
    SUM(CASE WHEN TRY_CAST(N_TLX_Av AS DECIMAL(10,4)) > 100.0 THEN 1 ELSE 0 END) AS n_tlx_above_100_count
FROM bronze.nature_mendeley_raw;

SELECT success,
       SUM(CASE WHEN NULLIF(LTRIM(RTRIM(rt)), '') IS NULL THEN 1 ELSE 0 END) AS blank_rt_rows,
       SUM(CASE WHEN NULLIF(LTRIM(RTRIM(rt)), '') IS NOT NULL THEN 1 ELSE 0 END) AS populated_rt_rows
FROM bronze.nature_rt_raw
GROUP BY success;
