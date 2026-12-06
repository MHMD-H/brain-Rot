USE [main-db];
GO

-- Run after a successful 002. Each query is a separate validation dimension.
-- Select the most recent successful transformation batch for audit queries.
DECLARE @batch UNIQUEIDENTIFIER=(SELECT TOP(1) batch_id FROM silver.eb_fl579_transformation_log WHERE source_name=N'Flash Eurobarometer 579' AND status='SUCCESS' ORDER BY transformation_id DESC);
-- Row reconciliation (both samples).
SELECT N'youths' AS sample,
 (SELECT COUNT_BIG(*) FROM bronze.eb_fl579_youths) AS bronze_rows,
 (SELECT COUNT_BIG(*) FROM silver.eb_fl579_youths) AS accepted_rows,
 (SELECT COUNT_BIG(*) FROM silver.eb_fl579_rejections WHERE batch_id=@batch AND sample=N'youths') AS rejected_rows,
 CASE WHEN (SELECT COUNT_BIG(*) FROM bronze.eb_fl579_youths)=(SELECT COUNT_BIG(*) FROM silver.eb_fl579_youths)+(SELECT COUNT_BIG(*) FROM silver.eb_fl579_rejections WHERE batch_id=@batch AND sample=N'youths') THEN 'PASS' ELSE 'FAIL' END AS reconciliation;
SELECT N'parents' AS sample,
 (SELECT COUNT_BIG(*) FROM bronze.eb_fl579_parents) AS bronze_rows,
 (SELECT COUNT_BIG(*) FROM silver.eb_fl579_parents) AS accepted_rows,
 (SELECT COUNT_BIG(*) FROM silver.eb_fl579_rejections WHERE batch_id=@batch AND sample=N'parents') AS rejected_rows,
 CASE WHEN (SELECT COUNT_BIG(*) FROM bronze.eb_fl579_parents)=(SELECT COUNT_BIG(*) FROM silver.eb_fl579_parents)+(SELECT COUNT_BIG(*) FROM silver.eb_fl579_rejections WHERE batch_id=@batch AND sample=N'parents') THEN 'PASS' ELSE 'FAIL' END AS reconciliation;
-- ID uniqueness and blankness.
SELECT 'youths' AS sample,COUNT_BIG(*) AS rows,COUNT(DISTINCT participant_id) AS distinct_ids,
 SUM(CASE WHEN NULLIF(LTRIM(RTRIM(participant_id)),'') IS NULL THEN 1 ELSE 0 END) AS blank_ids FROM silver.eb_fl579_youths;
SELECT 'parents' AS sample,COUNT_BIG(*) AS rows,COUNT(DISTINCT participant_id) AS distinct_ids,
 SUM(CASE WHEN NULLIF(LTRIM(RTRIM(participant_id)),'') IS NULL THEN 1 ELSE 0 END) AS blank_ids FROM silver.eb_fl579_parents;
-- Data types and conversion issues.
SELECT TABLE_NAME,COLUMN_NAME,DATA_TYPE,NUMERIC_PRECISION,NUMERIC_SCALE FROM INFORMATION_SCHEMA.COLUMNS
 WHERE TABLE_SCHEMA='silver' AND TABLE_NAME IN ('eb_fl579_youths','eb_fl579_parents') ORDER BY TABLE_NAME,ORDINAL_POSITION;
SELECT sample,source_column,raw_value,COUNT_BIG(*) AS issue_rows FROM silver.eb_fl579_conversion_issues
 WHERE batch_id=@batch GROUP BY sample,source_column,raw_value ORDER BY sample,source_column,issue_rows DESC;
-- Missing answers for every Silver question column (including coded missing numeric values).
SELECT N'youths' AS sample,N'response_sd1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_sd1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_sd2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_sd2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'mentioned_other_nationality' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [mentioned_other_nationality] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_d3c' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d3c] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_d4a' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d4a] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_sd4new' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_sd4new] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_d7' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d7] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_sd3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_sd3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q1_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q1_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q1_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q1_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q1_5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q1_6' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_6] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q1_7' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_7] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q1_8' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_8] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q1_9' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_9] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q1_10' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_10] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q1_11' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_11] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q1_12' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_12] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q1_13' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_13] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q1_14' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_14] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q2_1_hr' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q2_1_hr] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q2_2_hr' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q2_2_hr] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q2_1_min' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q2_1_min] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q2_2_min' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q2_2_min] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q2_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q2_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q2_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q2_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q3_1_hr' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_1_hr] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q3_2_hr' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_2_hr] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q3_3_hr' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_3_hr] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q3_4_hr' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_4_hr] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q3_5_hr' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_5_hr] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q3_1_min' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_1_min] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q3_2_min' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_2_min] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q3_3_min' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_3_min] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q3_4_min' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_4_min] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q3_5_min' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_5_min] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q2_1_r' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q2_1_r] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q2_2_r' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q2_2_r] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q3_1_r' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_1_r] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q3_2_r' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_2_r] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q3_3_r' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_3_r] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q3_4_r' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_4_r] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q3_5_r' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_5_r] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q4_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q4_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q4_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q4_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q6a' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q6a] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q6b_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q6b_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q6b_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q6b_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q6b_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q6b_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q6b_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q6b_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q6b_5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q6b_5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q6b_6' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q6b_6] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q6b_7' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q6b_7] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q6b_8' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q6b_8] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q6b_9' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q6b_9] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q6b_10' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q6b_10] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q7' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q7] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q8_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q8_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q8_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q8_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q8_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q8_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q8_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q8_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q8_5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q8_5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q9_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q9_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q9_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q9_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q9_5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9_5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q9_6' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9_6] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q9_7' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9_7] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q10_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q10_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q10_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q10_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q10_5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q10_6' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_6] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q10_7' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_7] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q10_8' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_8] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q10_9' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_9] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q10_10' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_10] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q10_11' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_11] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q10_12' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_12] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q10_13' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_13] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q11_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q11_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q11_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q11_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q11_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q11_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q11_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q11_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q11_5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q11_5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q11_6' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q11_6] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q11_7' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q11_7] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q11_8' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q11_8] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q11_9' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q11_9] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q11_10' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q11_10] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q11_11' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q11_11] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q12_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q12_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q12_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q12_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q12_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q12_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q12_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q12_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q13a' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13a] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q13b_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13b_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q13b_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13b_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q13b_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13b_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q13b_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13b_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q13b_5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13b_5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q13b_6' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13b_6] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q13b_7' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13b_7] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_q13b_8' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13b_8] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_dx1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_dx1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_d8' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d8] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_d8_r' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d8_r] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_d9' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d9] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'youths' AS sample,N'response_d9_r' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d9_r] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_youths
UNION ALL
SELECT N'parents' AS sample,N'response_scr1_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_scr1_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_scr1_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_scr1_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_scr2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_scr2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_d1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_d2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'mentioned_other_nationality' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [mentioned_other_nationality] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_d3c' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d3c] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_d4a' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d4a] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_d5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_d7' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d7] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_sd1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_sd1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_sd2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_sd2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_sd3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_sd3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q1_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q1_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q1_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q1_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q1_5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q1_6' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_6] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q1_7' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_7] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q1_8' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_8] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q1_9' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_9] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q1_10' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_10] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q1_11' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_11] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q1_12' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_12] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q1_13' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_13] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q1_14' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q1_14] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q2_1_hr' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q2_1_hr] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q2_2_hr' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q2_2_hr] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q2_1_min' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q2_1_min] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q2_2_min' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q2_2_min] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q3_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q3_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q3_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q5_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q5_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q5_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q5_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q5_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q5_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q5_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q5_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_dx1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_dx1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q6' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q6] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q7_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q7_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q7_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q7_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q7_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q7_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q7_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q7_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q8_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q8_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q8_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q8_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q8_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q8_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q8_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q8_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q8_5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q8_5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9a_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9a_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9a_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9a_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9a_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9a_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9a_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9a_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9a_5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9a_5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9b_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9b_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9b_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9b_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9b_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9b_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9b_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9b_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9b_5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9b_5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9b_6' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9b_6] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9b_7' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9b_7] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9b_8' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9b_8] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9c_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9c_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9c_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9c_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9c_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9c_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9c_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9c_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9c_5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9c_5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9c_6' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9c_6] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9c_7' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9c_7] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9c_8' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9c_8] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9c_9' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9c_9] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9c_10' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9c_10] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9c_11' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9c_11] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9c_12' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9c_12] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q9c_13' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q9c_13] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q10_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q10_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q10_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q10_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q10_5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q10_6' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_6] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q10_7' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_7] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q10_8' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_8] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q10_9' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_9] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q10_10' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_10] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q10_11' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q10_11] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q11' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q11] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q12_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q12_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q12_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q12_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q12_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q12_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q12_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q12_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q13_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q13_2_1' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13_2_1] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q13_2_2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13_2_2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q13_2_3' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13_2_3] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q13_2_4' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13_2_4] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q13_2_5' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13_2_5] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q13_2_6' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13_2_6] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q13_2_7' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13_2_7] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_q13_2_8' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_q13_2_8] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_dx2' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_dx2] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_d6a' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d6a] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_d6b' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d6b] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_d6c' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d6c] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_d6d' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d6d] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_d6e' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d6e] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_d8' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d8] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents
UNION ALL
SELECT N'parents' AS sample,N'response_d9' AS question_column,COUNT_BIG(*) AS total_rows,SUM(CASE WHEN [response_d9] IS NULL THEN CONVERT(bigint,1) ELSE CONVERT(bigint,0) END) AS null_answers FROM silver.eb_fl579_parents;

-- Nationality derivation: d3a_2 is the only source; NULL remains NULL.
SELECT 'youths' AS sample,b.d3a_2,s.mentioned_other_nationality,COUNT_BIG(*) AS rows
 FROM bronze.eb_fl579_youths b JOIN silver.eb_fl579_youths s ON LTRIM(RTRIM(b.uniqid))=s.participant_id
 GROUP BY b.d3a_2,s.mentioned_other_nationality;
SELECT 'parents' AS sample,b.d3a_2,s.mentioned_other_nationality,COUNT_BIG(*) AS rows
 FROM bronze.eb_fl579_parents b JOIN silver.eb_fl579_parents s ON LTRIM(RTRIM(b.uniqid))=s.participant_id
 GROUP BY b.d3a_2,s.mentioned_other_nationality;

-- Stronger row-level acceptance check: every eligible Bronze ID must be present
-- exactly once in its own Silver sample. This is independent of the counts above.
WITH eligible AS (
    SELECT LTRIM(RTRIM(uniqid)) AS participant_id
    FROM bronze.eb_fl579_youths
    WHERE NULLIF(LTRIM(RTRIM(uniqid)), '') IS NOT NULL
    GROUP BY LTRIM(RTRIM(uniqid)) HAVING COUNT_BIG(*) = 1
)
SELECT 'youths' AS sample,
       (SELECT COUNT_BIG(*) FROM (SELECT participant_id FROM eligible EXCEPT SELECT participant_id FROM silver.eb_fl579_youths) missing) AS eligible_missing_from_silver,
       (SELECT COUNT_BIG(*) FROM (SELECT participant_id FROM silver.eb_fl579_youths EXCEPT SELECT participant_id FROM eligible) extra) AS silver_ids_not_eligible;
WITH eligible AS (
    SELECT LTRIM(RTRIM(uniqid)) AS participant_id
    FROM bronze.eb_fl579_parents
    WHERE NULLIF(LTRIM(RTRIM(uniqid)), '') IS NOT NULL
    GROUP BY LTRIM(RTRIM(uniqid)) HAVING COUNT_BIG(*) = 1
)
SELECT 'parents' AS sample,
       (SELECT COUNT_BIG(*) FROM (SELECT participant_id FROM eligible EXCEPT SELECT participant_id FROM silver.eb_fl579_parents) missing) AS eligible_missing_from_silver,
       (SELECT COUNT_BIG(*) FROM (SELECT participant_id FROM silver.eb_fl579_parents EXCEPT SELECT participant_id FROM eligible) extra) AS silver_ids_not_eligible;

-- Derived nationality correctness, including missing and unexpected labels.
SELECT 'youths' AS sample, COUNT_BIG(*) AS mismatched_rows
FROM bronze.eb_fl579_youths b JOIN silver.eb_fl579_youths s
  ON LTRIM(RTRIM(b.uniqid)) = s.participant_id
WHERE ISNULL(CONVERT(INT,s.mentioned_other_nationality), -1) <>
      CASE WHEN LTRIM(RTRIM(b.d3a_2)) = 'Mentioned' THEN 1
           WHEN LTRIM(RTRIM(b.d3a_2)) = 'Not mentioned' THEN 0 ELSE -1 END;
SELECT 'parents' AS sample, COUNT_BIG(*) AS mismatched_rows
FROM bronze.eb_fl579_parents b JOIN silver.eb_fl579_parents s
  ON LTRIM(RTRIM(b.uniqid)) = s.participant_id
WHERE ISNULL(CONVERT(INT,s.mentioned_other_nationality), -1) <>
      CASE WHEN LTRIM(RTRIM(b.d3a_2)) = 'Mentioned' THEN 1
           WHEN LTRIM(RTRIM(b.d3a_2)) = 'Not mentioned' THEN 0 ELSE -1 END;
