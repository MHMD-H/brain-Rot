USE [main-db];
GO

IF OBJECT_ID(N'silver.eb_fl579_transformation_log', N'U') IS NULL
BEGIN
    CREATE TABLE silver.eb_fl579_transformation_log (
        transformation_id BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        batch_id UNIQUEIDENTIFIER NOT NULL,
        source_name NVARCHAR(200) NOT NULL,
        source_table NVARCHAR(257) NULL,
        target_table NVARCHAR(257) NOT NULL,
        started_at DATETIME2(3) NOT NULL,
        finished_at DATETIME2(3) NULL,
        rows_read BIGINT NULL,
        rows_written BIGINT NULL,
        rows_rejected BIGINT NULL,
        status VARCHAR(20) NOT NULL,
        message NVARCHAR(2000) NULL,
        CONSTRAINT CK_eb_fl579_transformation_log_rows_read CHECK (rows_read IS NULL OR rows_read >= 0),
        CONSTRAINT CK_eb_fl579_transformation_log_rows_written CHECK (rows_written IS NULL OR rows_written >= 0),
        CONSTRAINT CK_eb_fl579_transformation_log_rows_rejected CHECK (rows_rejected IS NULL OR rows_rejected >= 0),
        CONSTRAINT CK_eb_fl579_transformation_log_time CHECK (finished_at IS NULL OR finished_at >= started_at),
        CONSTRAINT CK_eb_fl579_transformation_log_status CHECK (status IN ('RUNNING', 'SUCCESS', 'FAILED'))
    );
END;
GO

-- Atomic full refresh. Run 001 first. The failure log is committed after rollback.
-- Start one batch; either all Silver changes commit or none do.
SET XACT_ABORT ON;
DECLARE @batch UNIQUEIDENTIFIER=NEWID(), @started DATETIME2(3)=SYSUTCDATETIME();
BEGIN TRY
 BEGIN TRANSACTION;
 -- Clear the previous Silver snapshot before loading this batch.
 DELETE FROM silver.eb_fl579_conversion_issues;
 DELETE FROM silver.eb_fl579_rejections;
 DELETE FROM silver.eb_fl579_question_metadata;
 DELETE FROM silver.eb_fl579_youths;
 DELETE FROM silver.eb_fl579_parents;

    -- Stage youth rows and count IDs within the youth sample.
    SELECT ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) AS run_row_number,
           COUNT_BIG(*) OVER (PARTITION BY NULLIF(LTRIM(RTRIM(uniqid)), '')) AS id_occurrences,
           b.*
    INTO #stage_youths
    FROM bronze.eb_fl579_youths AS b;
    -- Save each youth row rejected for a blank or repeated ID.
    INSERT silver.eb_fl579_rejections(batch_id,sample,run_row_number,raw_participant_id,reason,bronze_row_json)
    SELECT @batch,N'youths',b.run_row_number,b.uniqid,
           CASE WHEN NULLIF(LTRIM(RTRIM(b.uniqid)), '') IS NULL THEN 'BLANK_ID' ELSE 'DUPLICATE_ID' END,
           (SELECT b2.[studyno], b2.[doi], b2.[version], b2.[edition], b2.[survey], b2.[uniqid], b2.[serialid], b2.[demcntry], b2.[country], b2.[isocntry], b2.[language], b2.[sd1], b2.[sd2], b2.[d3a_1], b2.[d3a_2], b2.[d3a_3], b2.[d3b_20], b2.[d3b_59], b2.[d3b_57], b2.[d3b_89], b2.[d3b_68], b2.[d3b_70], b2.[d3b_75], b2.[d3b_102], b2.[d3b_110], b2.[d3b_134], b2.[d3b_166], b2.[d3b_12], b2.[d3b_184], b2.[d3b_197], b2.[d3b_22], b2.[d3b_55], b2.[d3b_56], b2.[d3b_64], b2.[d3b_100], b2.[d3b_135], b2.[d3b_133], b2.[d3b_153], b2.[d3b_179], b2.[d3b_189], b2.[d3b_202], b2.[d3b_200], b2.[d3b_98], b2.[d3b_998], b2.[d3b_999], b2.[d3c], b2.[d4a], b2.[sd4new], b2.[d7], b2.[sd3], b2.[q1_1], b2.[q1_2], b2.[q1_3], b2.[q1_4], b2.[q1_5], b2.[q1_6], b2.[q1_7], b2.[q1_8], b2.[q1_9], b2.[q1_10], b2.[q1_11], b2.[q1_12], b2.[q1_13], b2.[q1_14], b2.[q2_1_hr], b2.[q2_2_hr], b2.[q2_1_min], b2.[q2_2_min], b2.[q2_1], b2.[q2_2], b2.[q3_1_hr], b2.[q3_2_hr], b2.[q3_3_hr], b2.[q3_4_hr], b2.[q3_5_hr], b2.[q3_1_min], b2.[q3_2_min], b2.[q3_3_min], b2.[q3_4_min], b2.[q3_5_min], b2.[q2_1_r], b2.[q2_2_r], b2.[q3_1_r], b2.[q3_2_r], b2.[q3_3_r], b2.[q3_4_r], b2.[q3_5_r], b2.[q4_1], b2.[q4_2], b2.[q5], b2.[q6a], b2.[q6b_1], b2.[q6b_2], b2.[q6b_3], b2.[q6b_4], b2.[q6b_5], b2.[q6b_6], b2.[q6b_7], b2.[q6b_8], b2.[q6b_9], b2.[q6b_10], b2.[q7], b2.[q8_1], b2.[q8_2], b2.[q8_3], b2.[q8_4], b2.[q8_5], b2.[q9_1], b2.[q9_2], b2.[q9_3], b2.[q9_4], b2.[q9_5], b2.[q9_6], b2.[q9_7], b2.[q10_1], b2.[q10_2], b2.[q10_3], b2.[q10_4], b2.[q10_5], b2.[q10_6], b2.[q10_7], b2.[q10_8], b2.[q10_9], b2.[q10_10], b2.[q10_11], b2.[q10_12], b2.[q10_13], b2.[q11_1], b2.[q11_2], b2.[q11_3], b2.[q11_4], b2.[q11_5], b2.[q11_6], b2.[q11_7], b2.[q11_8], b2.[q11_9], b2.[q11_10], b2.[q11_11], b2.[q12_1], b2.[q12_2], b2.[q12_3], b2.[q12_4], b2.[q13a], b2.[q13b_1], b2.[q13b_2], b2.[q13b_3], b2.[q13b_4], b2.[q13b_5], b2.[q13b_6], b2.[q13b_7], b2.[q13b_8], b2.[dx1], b2.[d8], b2.[d8_r], b2.[d9], b2.[d9_r], b2.[w1], b2.[w87], b2.[w5], b2.[w6], b2.[w7], b2.[w9], b2.[w11], b2.[w14], b2.[w94], b2.[w102], b2.[w103], b2.[w100] FROM #stage_youths AS b2 WHERE b2.run_row_number=b.run_row_number FOR JSON PATH, INCLUDE_NULL_VALUES, WITHOUT_ARRAY_WRAPPER)
    FROM #stage_youths AS b
    WHERE NULLIF(LTRIM(RTRIM(b.uniqid)), '') IS NULL OR b.id_occurrences > 1;
    -- Load accepted youth rows, keeping missing answers NULL.
    INSERT silver.eb_fl579_youths ([archive_study_number], [study_doi], [archive_version], [archive_edition], [survey_name], [participant_id], [gesis_serial_id], [demoscopy_country], [country_label], [iso_country_code], [interview_language], [response_sd1], [response_sd2], [mentioned_other_nationality], [response_d3c], [response_d4a], [response_sd4new], [response_d7], [response_sd3], [response_q1_1], [response_q1_2], [response_q1_3], [response_q1_4], [response_q1_5], [response_q1_6], [response_q1_7], [response_q1_8], [response_q1_9], [response_q1_10], [response_q1_11], [response_q1_12], [response_q1_13], [response_q1_14], [response_q2_1_hr], [response_q2_2_hr], [response_q2_1_min], [response_q2_2_min], [response_q2_1], [response_q2_2], [response_q3_1_hr], [response_q3_2_hr], [response_q3_3_hr], [response_q3_4_hr], [response_q3_5_hr], [response_q3_1_min], [response_q3_2_min], [response_q3_3_min], [response_q3_4_min], [response_q3_5_min], [response_q2_1_r], [response_q2_2_r], [response_q3_1_r], [response_q3_2_r], [response_q3_3_r], [response_q3_4_r], [response_q3_5_r], [response_q4_1], [response_q4_2], [response_q5], [response_q6a], [response_q6b_1], [response_q6b_2], [response_q6b_3], [response_q6b_4], [response_q6b_5], [response_q6b_6], [response_q6b_7], [response_q6b_8], [response_q6b_9], [response_q6b_10], [response_q7], [response_q8_1], [response_q8_2], [response_q8_3], [response_q8_4], [response_q8_5], [response_q9_1], [response_q9_2], [response_q9_3], [response_q9_4], [response_q9_5], [response_q9_6], [response_q9_7], [response_q10_1], [response_q10_2], [response_q10_3], [response_q10_4], [response_q10_5], [response_q10_6], [response_q10_7], [response_q10_8], [response_q10_9], [response_q10_10], [response_q10_11], [response_q10_12], [response_q10_13], [response_q11_1], [response_q11_2], [response_q11_3], [response_q11_4], [response_q11_5], [response_q11_6], [response_q11_7], [response_q11_8], [response_q11_9], [response_q11_10], [response_q11_11], [response_q12_1], [response_q12_2], [response_q12_3], [response_q12_4], [response_q13a], [response_q13b_1], [response_q13b_2], [response_q13b_3], [response_q13b_4], [response_q13b_5], [response_q13b_6], [response_q13b_7], [response_q13b_8], [response_dx1], [response_d8], [response_d8_r], [response_d9], [response_d9_r], [weight_w1], [weight_w87], [weight_w5], [weight_w6], [weight_w7], [weight_w9], [weight_w11], [weight_w14], [weight_w94], [weight_w102], [weight_w103], [weight_w100])
    SELECT NULLIF(LTRIM(RTRIM(b.[studyno])), ''),
        NULLIF(LTRIM(RTRIM(b.[doi])), ''),
        NULLIF(LTRIM(RTRIM(b.[version])), ''),
        NULLIF(LTRIM(RTRIM(b.[edition])), ''),
        NULLIF(LTRIM(RTRIM(b.[survey])), ''),
        NULLIF(LTRIM(RTRIM(b.[uniqid])), ''),
        NULLIF(LTRIM(RTRIM(b.[serialid])), ''),
        NULLIF(LTRIM(RTRIM(b.[demcntry])), ''),
        NULLIF(LTRIM(RTRIM(b.[country])), ''),
        NULLIF(LTRIM(RTRIM(b.[isocntry])), ''),
        NULLIF(LTRIM(RTRIM(b.[language])), ''),
        NULLIF(LTRIM(RTRIM(b.[sd1])), ''),
        NULLIF(LTRIM(RTRIM(b.[sd2])), ''),
        CASE WHEN NULLIF(LTRIM(RTRIM(b.[d3a_2])), '') = 'Mentioned' THEN CONVERT(bit,1) WHEN NULLIF(LTRIM(RTRIM(b.[d3a_2])), '') = 'Not mentioned' THEN CONVERT(bit,0) END,
        NULLIF(LTRIM(RTRIM(b.[d3c])), ''),
        NULLIF(LTRIM(RTRIM(b.[d4a])), ''),
        NULLIF(LTRIM(RTRIM(b.[sd4new])), ''),
        NULLIF(LTRIM(RTRIM(b.[d7])), ''),
        NULLIF(LTRIM(RTRIM(b.[sd3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_5])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_6])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_7])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_8])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_9])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_10])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_11])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_12])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_13])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_14])), ''),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q2_1_hr])), '')),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q2_2_hr])), '')),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q2_1_min])), '')),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q2_2_min])), '')),
        NULLIF(LTRIM(RTRIM(b.[q2_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q2_2])), ''),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q3_1_hr])), '')),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q3_2_hr])), '')),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q3_3_hr])), '')),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q3_4_hr])), '')),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q3_5_hr])), '')),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q3_1_min])), '')),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q3_2_min])), '')),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q3_3_min])), '')),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q3_4_min])), '')),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q3_5_min])), '')),
        NULLIF(LTRIM(RTRIM(b.[q2_1_r])), ''),
        NULLIF(LTRIM(RTRIM(b.[q2_2_r])), ''),
        NULLIF(LTRIM(RTRIM(b.[q3_1_r])), ''),
        NULLIF(LTRIM(RTRIM(b.[q3_2_r])), ''),
        NULLIF(LTRIM(RTRIM(b.[q3_3_r])), ''),
        NULLIF(LTRIM(RTRIM(b.[q3_4_r])), ''),
        NULLIF(LTRIM(RTRIM(b.[q3_5_r])), ''),
        NULLIF(LTRIM(RTRIM(b.[q4_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q4_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q5])), ''),
        NULLIF(LTRIM(RTRIM(b.[q6a])), ''),
        NULLIF(LTRIM(RTRIM(b.[q6b_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q6b_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q6b_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q6b_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q6b_5])), ''),
        NULLIF(LTRIM(RTRIM(b.[q6b_6])), ''),
        NULLIF(LTRIM(RTRIM(b.[q6b_7])), ''),
        NULLIF(LTRIM(RTRIM(b.[q6b_8])), ''),
        NULLIF(LTRIM(RTRIM(b.[q6b_9])), ''),
        NULLIF(LTRIM(RTRIM(b.[q6b_10])), ''),
        NULLIF(LTRIM(RTRIM(b.[q7])), ''),
        NULLIF(LTRIM(RTRIM(b.[q8_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q8_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q8_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q8_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q8_5])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9_5])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9_6])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9_7])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_5])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_6])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_7])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_8])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_9])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_10])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_11])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_12])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_13])), ''),
        NULLIF(LTRIM(RTRIM(b.[q11_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q11_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q11_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q11_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q11_5])), ''),
        NULLIF(LTRIM(RTRIM(b.[q11_6])), ''),
        NULLIF(LTRIM(RTRIM(b.[q11_7])), ''),
        NULLIF(LTRIM(RTRIM(b.[q11_8])), ''),
        NULLIF(LTRIM(RTRIM(b.[q11_9])), ''),
        NULLIF(LTRIM(RTRIM(b.[q11_10])), ''),
        NULLIF(LTRIM(RTRIM(b.[q11_11])), ''),
        NULLIF(LTRIM(RTRIM(b.[q12_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q12_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q12_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q12_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13a])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13b_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13b_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13b_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13b_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13b_5])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13b_6])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13b_7])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13b_8])), ''),
        NULLIF(LTRIM(RTRIM(b.[dx1])), ''),
        NULLIF(LTRIM(RTRIM(b.[d8])), ''),
        NULLIF(LTRIM(RTRIM(b.[d8_r])), ''),
        NULLIF(LTRIM(RTRIM(b.[d9])), ''),
        NULLIF(LTRIM(RTRIM(b.[d9_r])), ''),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w1])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w87])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w5])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w6])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w7])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w9])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w11])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w14])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w94])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w102])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w103])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w100])), ''))
    FROM #stage_youths AS b
    WHERE NULLIF(LTRIM(RTRIM(b.uniqid)), '') IS NOT NULL AND b.id_occurrences=1;
    -- Record youth values that could not be converted.
    INSERT silver.eb_fl579_conversion_issues(batch_id,sample,run_row_number,participant_id,source_column,raw_value,action_taken)
    SELECT @batch,N'youths',b.run_row_number,b.uniqid,i.source_column,i.raw_value,'SET_NULL'
    FROM #stage_youths AS b
    CROSS APPLY ( SELECT N'd3a_2' AS source_column, b.[d3a_2] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[d3a_2])), '') IS NOT NULL AND b.[d3a_2] NOT IN ('Mentioned','Not mentioned')
        UNION ALL
        SELECT N'q2_1_hr' AS source_column, b.[q2_1_hr] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q2_1_hr])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q2_1_hr]) IS NULL
        UNION ALL
        SELECT N'q2_2_hr' AS source_column, b.[q2_2_hr] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q2_2_hr])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q2_2_hr]) IS NULL
        UNION ALL
        SELECT N'q2_1_min' AS source_column, b.[q2_1_min] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q2_1_min])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q2_1_min]) IS NULL
        UNION ALL
        SELECT N'q2_2_min' AS source_column, b.[q2_2_min] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q2_2_min])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q2_2_min]) IS NULL
        UNION ALL
        SELECT N'q3_1_hr' AS source_column, b.[q3_1_hr] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q3_1_hr])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q3_1_hr]) IS NULL
        UNION ALL
        SELECT N'q3_2_hr' AS source_column, b.[q3_2_hr] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q3_2_hr])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q3_2_hr]) IS NULL
        UNION ALL
        SELECT N'q3_3_hr' AS source_column, b.[q3_3_hr] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q3_3_hr])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q3_3_hr]) IS NULL
        UNION ALL
        SELECT N'q3_4_hr' AS source_column, b.[q3_4_hr] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q3_4_hr])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q3_4_hr]) IS NULL
        UNION ALL
        SELECT N'q3_5_hr' AS source_column, b.[q3_5_hr] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q3_5_hr])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q3_5_hr]) IS NULL
        UNION ALL
        SELECT N'q3_1_min' AS source_column, b.[q3_1_min] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q3_1_min])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q3_1_min]) IS NULL
        UNION ALL
        SELECT N'q3_2_min' AS source_column, b.[q3_2_min] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q3_2_min])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q3_2_min]) IS NULL
        UNION ALL
        SELECT N'q3_3_min' AS source_column, b.[q3_3_min] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q3_3_min])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q3_3_min]) IS NULL
        UNION ALL
        SELECT N'q3_4_min' AS source_column, b.[q3_4_min] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q3_4_min])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q3_4_min]) IS NULL
        UNION ALL
        SELECT N'q3_5_min' AS source_column, b.[q3_5_min] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q3_5_min])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q3_5_min]) IS NULL
        UNION ALL
        SELECT N'w1' AS source_column, b.[w1] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w1])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w1]) IS NULL
        UNION ALL
        SELECT N'w87' AS source_column, b.[w87] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w87])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w87]) IS NULL
        UNION ALL
        SELECT N'w5' AS source_column, b.[w5] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w5])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w5]) IS NULL
        UNION ALL
        SELECT N'w6' AS source_column, b.[w6] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w6])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w6]) IS NULL
        UNION ALL
        SELECT N'w7' AS source_column, b.[w7] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w7])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w7]) IS NULL
        UNION ALL
        SELECT N'w9' AS source_column, b.[w9] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w9])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w9]) IS NULL
        UNION ALL
        SELECT N'w11' AS source_column, b.[w11] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w11])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w11]) IS NULL
        UNION ALL
        SELECT N'w14' AS source_column, b.[w14] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w14])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w14]) IS NULL
        UNION ALL
        SELECT N'w94' AS source_column, b.[w94] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w94])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w94]) IS NULL
        UNION ALL
        SELECT N'w102' AS source_column, b.[w102] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w102])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w102]) IS NULL
        UNION ALL
        SELECT N'w103' AS source_column, b.[w103] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w103])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w103]) IS NULL
        UNION ALL
        SELECT N'w100' AS source_column, b.[w100] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w100])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w100]) IS NULL ) AS i
    WHERE NULLIF(LTRIM(RTRIM(b.uniqid)), '') IS NOT NULL AND b.id_occurrences=1;
    -- Record the youth row counts for this successful batch.
    INSERT silver.eb_fl579_transformation_log(batch_id,source_name,source_table,target_table,started_at,finished_at,rows_read,rows_written,rows_rejected,status,message)
    SELECT @batch,N'Flash Eurobarometer 579',N'bronze.eb_fl579_youths',N'silver.eb_fl579_youths',@started,SYSUTCDATETIME(),
           (SELECT COUNT_BIG(*) FROM #stage_youths),
           (SELECT COUNT_BIG(*) FROM silver.eb_fl579_youths),
           (SELECT COUNT_BIG(*) FROM silver.eb_fl579_rejections WHERE batch_id=@batch AND sample=N'youths'),
           'SUCCESS',N'Full refresh; all duplicate IDs rejected within sample';
    DROP TABLE #stage_youths;

    -- Stage parent rows and count IDs within the parent sample.
    SELECT ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) AS run_row_number,
           COUNT_BIG(*) OVER (PARTITION BY NULLIF(LTRIM(RTRIM(uniqid)), '')) AS id_occurrences,
           b.*
    INTO #stage_parents
    FROM bronze.eb_fl579_parents AS b;
    -- Save each parent row rejected for a blank or repeated ID.
    INSERT silver.eb_fl579_rejections(batch_id,sample,run_row_number,raw_participant_id,reason,bronze_row_json)
    SELECT @batch,N'parents',b.run_row_number,b.uniqid,
           CASE WHEN NULLIF(LTRIM(RTRIM(b.uniqid)), '') IS NULL THEN 'BLANK_ID' ELSE 'DUPLICATE_ID' END,
           (SELECT b2.[studyno], b2.[doi], b2.[version], b2.[edition], b2.[survey], b2.[uniqid], b2.[serialid], b2.[demcntry], b2.[country], b2.[isocntry], b2.[language], b2.[scr1_1], b2.[scr1_2], b2.[scr2], b2.[d1], b2.[d2], b2.[d3a_1], b2.[d3a_2], b2.[d3a_3], b2.[d3b_20], b2.[d3b_59], b2.[d3b_57], b2.[d3b_89], b2.[d3b_68], b2.[d3b_70], b2.[d3b_75], b2.[d3b_102], b2.[d3b_110], b2.[d3b_134], b2.[d3b_166], b2.[d3b_12], b2.[d3b_184], b2.[d3b_197], b2.[d3b_22], b2.[d3b_55], b2.[d3b_56], b2.[d3b_64], b2.[d3b_100], b2.[d3b_135], b2.[d3b_133], b2.[d3b_153], b2.[d3b_179], b2.[d3b_189], b2.[d3b_202], b2.[d3b_200], b2.[d3b_98], b2.[d3b_998], b2.[d3b_999], b2.[d3c], b2.[d4a], b2.[d5], b2.[d7], b2.[sd1], b2.[sd2], b2.[sd3], b2.[q1_1], b2.[q1_2], b2.[q1_3], b2.[q1_4], b2.[q1_5], b2.[q1_6], b2.[q1_7], b2.[q1_8], b2.[q1_9], b2.[q1_10], b2.[q1_11], b2.[q1_12], b2.[q1_13], b2.[q1_14], b2.[q2_1_hr], b2.[q2_2_hr], b2.[q2_1_min], b2.[q2_2_min], b2.[q3_1], b2.[q3_2], b2.[q4], b2.[q5_1], b2.[q5_2], b2.[q5_3], b2.[q5_4], b2.[dx1], b2.[q6], b2.[q7_1], b2.[q7_2], b2.[q7_3], b2.[q7_4], b2.[q8_1], b2.[q8_2], b2.[q8_3], b2.[q8_4], b2.[q8_5], b2.[q9a_1], b2.[q9a_2], b2.[q9a_3], b2.[q9a_4], b2.[q9a_5], b2.[q9b_1], b2.[q9b_2], b2.[q9b_3], b2.[q9b_4], b2.[q9b_5], b2.[q9b_6], b2.[q9b_7], b2.[q9b_8], b2.[q9c_1], b2.[q9c_2], b2.[q9c_3], b2.[q9c_4], b2.[q9c_5], b2.[q9c_6], b2.[q9c_7], b2.[q9c_8], b2.[q9c_9], b2.[q9c_10], b2.[q9c_11], b2.[q9c_12], b2.[q9c_13], b2.[q10_1], b2.[q10_2], b2.[q10_3], b2.[q10_4], b2.[q10_5], b2.[q10_6], b2.[q10_7], b2.[q10_8], b2.[q10_9], b2.[q10_10], b2.[q10_11], b2.[q11], b2.[q12_1], b2.[q12_2], b2.[q12_3], b2.[q12_4], b2.[q13_1], b2.[q13_2_1], b2.[q13_2_2], b2.[q13_2_3], b2.[q13_2_4], b2.[q13_2_5], b2.[q13_2_6], b2.[q13_2_7], b2.[q13_2_8], b2.[dx2], b2.[d6a], b2.[d6b], b2.[d6c], b2.[d6d], b2.[d6e], b2.[d8], b2.[d9], b2.[w1], b2.[w87], b2.[w5], b2.[w6], b2.[w7], b2.[w9], b2.[w11], b2.[w14], b2.[w94], b2.[w102], b2.[w103], b2.[w100] FROM #stage_parents AS b2 WHERE b2.run_row_number=b.run_row_number FOR JSON PATH, INCLUDE_NULL_VALUES, WITHOUT_ARRAY_WRAPPER)
    FROM #stage_parents AS b
    WHERE NULLIF(LTRIM(RTRIM(b.uniqid)), '') IS NULL OR b.id_occurrences > 1;
    -- Load accepted parent rows, keeping missing answers NULL.
    INSERT silver.eb_fl579_parents ([archive_study_number], [study_doi], [archive_version], [archive_edition], [survey_name], [participant_id], [gesis_serial_id], [demoscopy_country], [country_label], [iso_country_code], [interview_language], [response_scr1_1], [response_scr1_2], [response_scr2], [response_d1], [response_d2], [mentioned_other_nationality], [response_d3c], [response_d4a], [response_d5], [response_d7], [response_sd1], [response_sd2], [response_sd3], [response_q1_1], [response_q1_2], [response_q1_3], [response_q1_4], [response_q1_5], [response_q1_6], [response_q1_7], [response_q1_8], [response_q1_9], [response_q1_10], [response_q1_11], [response_q1_12], [response_q1_13], [response_q1_14], [response_q2_1_hr], [response_q2_2_hr], [response_q2_1_min], [response_q2_2_min], [response_q3_1], [response_q3_2], [response_q4], [response_q5_1], [response_q5_2], [response_q5_3], [response_q5_4], [response_dx1], [response_q6], [response_q7_1], [response_q7_2], [response_q7_3], [response_q7_4], [response_q8_1], [response_q8_2], [response_q8_3], [response_q8_4], [response_q8_5], [response_q9a_1], [response_q9a_2], [response_q9a_3], [response_q9a_4], [response_q9a_5], [response_q9b_1], [response_q9b_2], [response_q9b_3], [response_q9b_4], [response_q9b_5], [response_q9b_6], [response_q9b_7], [response_q9b_8], [response_q9c_1], [response_q9c_2], [response_q9c_3], [response_q9c_4], [response_q9c_5], [response_q9c_6], [response_q9c_7], [response_q9c_8], [response_q9c_9], [response_q9c_10], [response_q9c_11], [response_q9c_12], [response_q9c_13], [response_q10_1], [response_q10_2], [response_q10_3], [response_q10_4], [response_q10_5], [response_q10_6], [response_q10_7], [response_q10_8], [response_q10_9], [response_q10_10], [response_q10_11], [response_q11], [response_q12_1], [response_q12_2], [response_q12_3], [response_q12_4], [response_q13_1], [response_q13_2_1], [response_q13_2_2], [response_q13_2_3], [response_q13_2_4], [response_q13_2_5], [response_q13_2_6], [response_q13_2_7], [response_q13_2_8], [response_dx2], [response_d6a], [response_d6b], [response_d6c], [response_d6d], [response_d6e], [response_d8], [response_d9], [weight_w1], [weight_w87], [weight_w5], [weight_w6], [weight_w7], [weight_w9], [weight_w11], [weight_w14], [weight_w94], [weight_w102], [weight_w103], [weight_w100])
    SELECT NULLIF(LTRIM(RTRIM(b.[studyno])), ''),
        NULLIF(LTRIM(RTRIM(b.[doi])), ''),
        NULLIF(LTRIM(RTRIM(b.[version])), ''),
        NULLIF(LTRIM(RTRIM(b.[edition])), ''),
        NULLIF(LTRIM(RTRIM(b.[survey])), ''),
        NULLIF(LTRIM(RTRIM(b.[uniqid])), ''),
        NULLIF(LTRIM(RTRIM(b.[serialid])), ''),
        NULLIF(LTRIM(RTRIM(b.[demcntry])), ''),
        NULLIF(LTRIM(RTRIM(b.[country])), ''),
        NULLIF(LTRIM(RTRIM(b.[isocntry])), ''),
        NULLIF(LTRIM(RTRIM(b.[language])), ''),
        NULLIF(LTRIM(RTRIM(b.[scr1_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[scr1_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[scr2])), ''),
        NULLIF(LTRIM(RTRIM(b.[d1])), ''),
        NULLIF(LTRIM(RTRIM(b.[d2])), ''),
        CASE WHEN NULLIF(LTRIM(RTRIM(b.[d3a_2])), '') = 'Mentioned' THEN CONVERT(bit,1) WHEN NULLIF(LTRIM(RTRIM(b.[d3a_2])), '') = 'Not mentioned' THEN CONVERT(bit,0) END,
        NULLIF(LTRIM(RTRIM(b.[d3c])), ''),
        NULLIF(LTRIM(RTRIM(b.[d4a])), ''),
        NULLIF(LTRIM(RTRIM(b.[d5])), ''),
        NULLIF(LTRIM(RTRIM(b.[d7])), ''),
        NULLIF(LTRIM(RTRIM(b.[sd1])), ''),
        NULLIF(LTRIM(RTRIM(b.[sd2])), ''),
        NULLIF(LTRIM(RTRIM(b.[sd3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_5])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_6])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_7])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_8])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_9])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_10])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_11])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_12])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_13])), ''),
        NULLIF(LTRIM(RTRIM(b.[q1_14])), ''),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q2_1_hr])), '')),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q2_2_hr])), '')),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q2_1_min])), '')),
        TRY_CONVERT(DECIMAL(4,1), NULLIF(LTRIM(RTRIM(b.[q2_2_min])), '')),
        NULLIF(LTRIM(RTRIM(b.[q3_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q3_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q5_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q5_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q5_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q5_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[dx1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q6])), ''),
        NULLIF(LTRIM(RTRIM(b.[q7_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q7_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q7_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q7_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q8_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q8_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q8_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q8_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q8_5])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9a_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9a_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9a_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9a_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9a_5])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9b_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9b_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9b_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9b_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9b_5])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9b_6])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9b_7])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9b_8])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9c_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9c_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9c_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9c_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9c_5])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9c_6])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9c_7])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9c_8])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9c_9])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9c_10])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9c_11])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9c_12])), ''),
        NULLIF(LTRIM(RTRIM(b.[q9c_13])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_5])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_6])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_7])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_8])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_9])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_10])), ''),
        NULLIF(LTRIM(RTRIM(b.[q10_11])), ''),
        NULLIF(LTRIM(RTRIM(b.[q11])), ''),
        NULLIF(LTRIM(RTRIM(b.[q12_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q12_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q12_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q12_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13_2_1])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13_2_2])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13_2_3])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13_2_4])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13_2_5])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13_2_6])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13_2_7])), ''),
        NULLIF(LTRIM(RTRIM(b.[q13_2_8])), ''),
        NULLIF(LTRIM(RTRIM(b.[dx2])), ''),
        NULLIF(LTRIM(RTRIM(b.[d6a])), ''),
        NULLIF(LTRIM(RTRIM(b.[d6b])), ''),
        NULLIF(LTRIM(RTRIM(b.[d6c])), ''),
        NULLIF(LTRIM(RTRIM(b.[d6d])), ''),
        NULLIF(LTRIM(RTRIM(b.[d6e])), ''),
        NULLIF(LTRIM(RTRIM(b.[d8])), ''),
        NULLIF(LTRIM(RTRIM(b.[d9])), ''),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w1])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w87])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w5])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w6])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w7])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w9])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w11])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w14])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w94])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w102])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w103])), '')),
        TRY_CONVERT(DECIMAL(20,16), NULLIF(LTRIM(RTRIM(b.[w100])), ''))
    FROM #stage_parents AS b
    WHERE NULLIF(LTRIM(RTRIM(b.uniqid)), '') IS NOT NULL AND b.id_occurrences=1;
    -- Record parent values that could not be converted.
    INSERT silver.eb_fl579_conversion_issues(batch_id,sample,run_row_number,participant_id,source_column,raw_value,action_taken)
    SELECT @batch,N'parents',b.run_row_number,b.uniqid,i.source_column,i.raw_value,'SET_NULL'
    FROM #stage_parents AS b
    CROSS APPLY ( SELECT N'd3a_2' AS source_column, b.[d3a_2] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[d3a_2])), '') IS NOT NULL AND b.[d3a_2] NOT IN ('Mentioned','Not mentioned')
        UNION ALL
        SELECT N'q2_1_hr' AS source_column, b.[q2_1_hr] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q2_1_hr])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q2_1_hr]) IS NULL
        UNION ALL
        SELECT N'q2_2_hr' AS source_column, b.[q2_2_hr] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q2_2_hr])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q2_2_hr]) IS NULL
        UNION ALL
        SELECT N'q2_1_min' AS source_column, b.[q2_1_min] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q2_1_min])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q2_1_min]) IS NULL
        UNION ALL
        SELECT N'q2_2_min' AS source_column, b.[q2_2_min] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[q2_2_min])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(4,1), b.[q2_2_min]) IS NULL
        UNION ALL
        SELECT N'w1' AS source_column, b.[w1] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w1])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w1]) IS NULL
        UNION ALL
        SELECT N'w87' AS source_column, b.[w87] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w87])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w87]) IS NULL
        UNION ALL
        SELECT N'w5' AS source_column, b.[w5] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w5])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w5]) IS NULL
        UNION ALL
        SELECT N'w6' AS source_column, b.[w6] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w6])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w6]) IS NULL
        UNION ALL
        SELECT N'w7' AS source_column, b.[w7] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w7])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w7]) IS NULL
        UNION ALL
        SELECT N'w9' AS source_column, b.[w9] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w9])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w9]) IS NULL
        UNION ALL
        SELECT N'w11' AS source_column, b.[w11] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w11])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w11]) IS NULL
        UNION ALL
        SELECT N'w14' AS source_column, b.[w14] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w14])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w14]) IS NULL
        UNION ALL
        SELECT N'w94' AS source_column, b.[w94] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w94])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w94]) IS NULL
        UNION ALL
        SELECT N'w102' AS source_column, b.[w102] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w102])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w102]) IS NULL
        UNION ALL
        SELECT N'w103' AS source_column, b.[w103] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w103])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w103]) IS NULL
        UNION ALL
        SELECT N'w100' AS source_column, b.[w100] AS raw_value WHERE NULLIF(LTRIM(RTRIM(b.[w100])), '') IS NOT NULL AND TRY_CONVERT(DECIMAL(20,16), b.[w100]) IS NULL ) AS i
    WHERE NULLIF(LTRIM(RTRIM(b.uniqid)), '') IS NOT NULL AND b.id_occurrences=1;
    -- Record the parent row counts for this successful batch.
    INSERT silver.eb_fl579_transformation_log(batch_id,source_name,source_table,target_table,started_at,finished_at,rows_read,rows_written,rows_rejected,status,message)
    SELECT @batch,N'Flash Eurobarometer 579',N'bronze.eb_fl579_parents',N'silver.eb_fl579_parents',@started,SYSUTCDATETIME(),
           (SELECT COUNT_BIG(*) FROM #stage_parents),
           (SELECT COUNT_BIG(*) FROM silver.eb_fl579_parents),
           (SELECT COUNT_BIG(*) FROM silver.eb_fl579_rejections WHERE batch_id=@batch AND sample=N'parents'),
           'SUCCESS',N'Full refresh; all duplicate IDs rejected within sample';
    DROP TABLE #stage_parents;
 -- Load youth question metadata and source-code references.
 INSERT silver.eb_fl579_question_metadata(sample,target_column,source_column,question_text,response_codes,codebook_reference,verification_status) VALUES
 (N'youths',N'response_sd1',N'sd1',N'GENDER',N'{"1": "A boy", "2": "A girl", "3": "None of the above / Non-binary / Do not recognize yourself in above categories / Prefer not to say"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:sd1); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_sd2',N'sd2',N'AGE EXACT',N'{"1": "13 years old", "2": "14 years old", "3": "15 years old", "4": "16 years old", "5": "17 years old", "6": "18 years old"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:sd2); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'mentioned_other_nationality',N'd3a_2',N'NATIONALITY: OTHER',N'{"0": "Not mentioned", "1": "Mentioned"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:d3a_2); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_d3c',N'd3c',N'NATIONALITY: PERMANENT RESIDENTS',N'{"1": "Yes", "2": "No", "9": "Has nationality of survey country"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:d3c); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_d4a',N'd4a',N'REGION - ALL COUNTRIES',N'{}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:d4a); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_sd4new',N'sd4new',N'EDUCATION',N'{"1": "Less than lower secondary education (including no formal education, early childhood education, primary educ) ISCED 0-1", "2": "Lower secondary education ISCED 2", "3": "Upper secondary education ISCED 3", "4": "Post-secondary non-tertiary education ISCED 4", "5": "Lower tertiary education, BA level (including short cycle tertiary education ISCED 5-6", "6": "Higher tertiary education (MA level or higher) ISCED 7-8", "10": "Don’t know / no answer"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:sd4new); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_d7',N'd7',N'TYPE OF COMMUNITY',N'{"1": "a rural area or village", "2": "a small or medium-sized town", "3": "a large town/city", "998": "don’t know"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:d7); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_sd3',N'sd3',N'SD3 At what age did you get your own smartphone?',N'{"1": "Before 10 years old", "2": "10 years old", "3": "11 years old", "4": "12 years old", "5": "13 years old", "6": "14 years old", "7": "15 years old", "8": "16 years old", "9": "17 years old", "10": "18 years old", "11": "I don’t have my own smartphone", "12": "I don’t remember"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:sd3); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_q1_1',N'q1_1',N'Q1 Which of the following situations, if any, have happened to you in the past 3',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q1_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q1_2',N'q1_2',N'Q1 Which of the following situations, if any, have happened to you in the past 3',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q1_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q1_3',N'q1_3',N'Q1 Which of the following situations, if any, have happened to you in the past 3',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q1_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q1_4',N'q1_4',N'Q1 Which of the following situations, if any, have happened to you in the past 3',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q1_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q1_5',N'q1_5',N'Q1 Which of the following situations, if any, have happened to you in the past 3',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q1_5); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q1_6',N'q1_6',N'Q1 Which of the following situations, if any, have happened to you in the past 3',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q1_6); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q1_7',N'q1_7',N'Q1 Which of the following situations, if any, have happened to you in the past 3',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q1_7); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q1_8',N'q1_8',N'Q1 Which of the following situations, if any, have happened to you in the past 3',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q1_8); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q1_9',N'q1_9',N'Q1 Which of the following situations, if any, have happened to you in the past 3',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q1_9); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q1_10',N'q1_10',N'Q1 Which of the following situations, if any, have happened to you in the past 3',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q1_10); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q1_11',N'q1_11',N'Q1 Which of the following situations, if any, have happened to you in the past 3',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q1_11); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q1_12',N'q1_12',N'Q1 Which of the following situations, if any, have happened to you in the past 3',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q1_12); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q1_13',N'q1_13',N'Q1 Which of the following situations, if any, have happened to you in the past 3',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q1_13); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q1_14',N'q1_14',N'Q1 Which of the following situations, if any, have happened to you in the past 3',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q1_14); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q2_1_hr',N'q2_1_hr',N'On a typical school day',N'{"99": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q2_1_hr); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q2_2_hr',N'q2_2_hr',N'During the weekend (Saturday or Sunday)',N'{"99": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q2_2_hr); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q2_1_min',N'q2_1_min',N'On a typical school day',N'{"99": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q2_1_min); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q2_2_min',N'q2_2_min',N'During the weekend (Saturday or Sunday)',N'{"99": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q2_2_min); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q2_1',N'q2_1',N'Q2a How much time on average do you think you spend on screens (smartphone, comp',N'{"0": "No", "1": "Yes"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q2_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q2_2',N'q2_2',N'Q2a How much time on average do you think you spend on screens (smartphone, comp',N'{"0": "No", "1": "Yes"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q2_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q3_1_hr',N'q3_1_hr',N'School purposes or homework',N'{".a": "DK", ".b": "Inap. (not 1-60 in q2_1_min and not 1-24 in q_2_1_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q3_1_hr); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q3_2_hr',N'q3_2_hr',N'Using social media',N'{".a": "DK", ".b": "Inap. (not 1-60 in q2_1_min and not 1-24 in q_2_1_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q3_2_hr); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q3_3_hr',N'q3_3_hr',N'Using messaging apps',N'{".a": "DK", ".b": "Inap. (not 1-60 in q2_1_min and not 1-24 in q_2_1_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q3_3_hr); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q3_4_hr',N'q3_4_hr',N'Watching TV / videos / streaming',N'{".a": "DK", ".b": "Inap. (not 1-60 in q2_1_min and not 1-24 in q_2_1_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q3_4_hr); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q3_5_hr',N'q3_5_hr',N'Gaming',N'{".a": "DK", ".b": "Inap. (not 1-60 in q2_1_min and not 1-24 in q_2_1_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q3_5_hr); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q3_1_min',N'q3_1_min',N'School purposes or homework',N'{".a": "DK", ".b": "Inap. (not 1-60 in q2_1_min and not 1-24 in q_2_1_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q3_1_min); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q3_2_min',N'q3_2_min',N'Using social media',N'{".a": "DK", ".b": "Inap. (not 1-60 in q2_1_min and not 1-24 in q_2_1_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q3_2_min); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q3_3_min',N'q3_3_min',N'Using messaging apps',N'{".a": "DK", ".b": "Inap. (not 1-60 in q2_1_min and not 1-24 in q_2_1_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q3_3_min); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q3_4_min',N'q3_4_min',N'Watching TV / videos / streaming',N'{".a": "DK", ".b": "Inap. (not 1-60 in q2_1_min and not 1-24 in q_2_1_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q3_4_min); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q3_5_min',N'q3_5_min',N'Gaming',N'{".a": "DK", ".b": "Inap. (not 1-60 in q2_1_min and not 1-24 in q_2_1_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q3_5_min); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q2_1_r',N'q2_1_r',N'Time spent on screen - On a typical school day',N'{"1": "Less than 2 hours", "2": "2 to less than 4 hours", "3": "4 to less than 6 hours", "4": "6 to less than 8 hours", "5": "8 to less than 10 hours", "6": "10 to less than 12 hours", "7": "12 and more hours", "8": "Don''t Know"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q2_1_r); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_q2_2_r',N'q2_2_r',N'Time spent on screen - During the weekend (Saturday or Sunday)',N'{"1": "Less than 2 hours", "2": "2 to less than 4 hours", "3": "4 to less than 6 hours", "4": "6 to less than 8 hours", "5": "8 to less than 10 hours", "6": "10 to less than 12 hours", "7": "12 and more hours", "8": "Don''t Know"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q2_2_r); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_q3_1_r',N'q3_1_r',N'Time spent on screen - School purposes or homework',N'{"1": "Less than 1 hour", "2": "1 to less than 3 hours", "3": "3 to less than 5 hours", "4": "5 and more hours", "5": "Don''t Know", "999": "Inap. (not 1-60 in q2_1_min and not 1-24 in q_2_1_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q3_1_r); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_q3_2_r',N'q3_2_r',N'Time spent on screen - Using social media',N'{"1": "Less than 1 hour", "2": "1 to less than 3 hours", "3": "3 to less than 5 hours", "4": "5 and more hours", "5": "Don''t Know", "999": "Inap. (not 1-60 in q2_1_min and not 1-24 in q_2_1_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q3_2_r); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_q3_3_r',N'q3_3_r',N'Time spent on screen - Using messaging apps',N'{"1": "Less than 1 hour", "2": "1 to less than 3 hours", "3": "3 to less than 5 hours", "4": "5 and more hours", "5": "Don''t Know", "999": "Inap. (not 1-60 in q2_1_min and not 1-24 in q_2_1_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q3_3_r); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_q3_4_r',N'q3_4_r',N'Time spent on screen - Watching TV / videos / streaming',N'{"1": "Less than 1 hour", "2": "1 to less than 3 hours", "3": "3 to less than 5 hours", "4": "5 and more hours", "5": "Don''t Know", "999": "Inap. (not 1-60 in q2_1_min and not 1-24 in q_2_1_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q3_4_r); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_q3_5_r',N'q3_5_r',N'Time spent on screen - Gaming',N'{"1": "Less than 1 hour", "2": "1 to less than 3 hours", "3": "3 to less than 5 hours", "4": "5 and more hours", "5": "Don''t Know", "999": "Inap. (not 1-60 in q2_1_min and not 1-24 in q_2_1_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q3_5_r); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_q4_1',N'q4_1',N'Q4 And, overall, would you say the amount of time you spend [on screens/on socia',N'{"1": "Too much", "2": "About the right amount", "3": "Too little", "4": "Don’t know"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q4_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q4_2',N'q4_2',N'Q4 And, overall, would you say the amount of time you spend [on screens/on socia',N'{"1": "Too much", "2": "About the right amount", "3": "Too little", "4": "Don’t know"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q4_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q5',N'q5',N'Q5 Overall, do you think screens have a positive or negative impact on the lives',N'{"1": "Very positive impact", "2": "Rather positive impact", "3": "Neither positive nor negative impact", "4": "Rather negative impact", "5": "Very negative impact", "6": "Don’t know"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q5); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q6a',N'q6a',N'Q6a What are the main reasons why you use social media? Firstly?',N'{"1": "Staying in contact with friends or family", "2": "Entertainment", "3": "Following the content of influencers or creators", "4": "Following news or gathering information", "5": "Expressing myself or sharing content", "6": "Participating in online group discussions", "7": "Getting likes, comments or followers", "8": "Meeting new people", "9": "I have nothing else to do", "10": "Don’t know", ".a": "Inap. (not 1-60 in q3_2_min and not 1-24 in q_3_2_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q6a); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_q6b_1',N'q6b_1',N'Q6b For which  reasons do you use social media? : Staying in contact with friend',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q6b_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q6b_2',N'q6b_2',N'Q6b For which  reasons do you use social media? : Entertainment',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q6b_2); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_q6b_3',N'q6b_3',N'Q6b For which  reasons do you use social media? : Following the content of influ',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q6b_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q6b_4',N'q6b_4',N'Q6b For which  reasons do you use social media? : Following news or gathering in',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q6b_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q6b_5',N'q6b_5',N'Q6b For which  reasons do you use social media? : Expressing myself or sharing c',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q6b_5); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q6b_6',N'q6b_6',N'Q6b For which  reasons do you use social media? : Participating in online group ',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q6b_6); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q6b_7',N'q6b_7',N'Q6b For which  reasons do you use social media? : Getting likes, comments or fol',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q6b_7); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q6b_8',N'q6b_8',N'Q6b For which  reasons do you use social media? : Meeting new people',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q6b_8); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_q6b_9',N'q6b_9',N'Q6b For which  reasons do you use social media? : I have nothing else to do',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q6b_9); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_q6b_10',N'q6b_10',N'Q6b For which  reasons do you use social media? : Don’t know',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q6b_10); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_q7',N'q7',N'Q7 Overall, would you say social media have a positive or negative impact on you',N'{"1": "Very positive", "2": "Rather positive", "3": "Neither positive nor negative", "4": "Rather negative", "5": "Very negative", "6": "Don’t know", ".a": "Inap. (not 1-60 in q3_2_min and not 1-24 in q_3_2_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q7); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q8_1',N'q8_1',N'Q8 To what extent do you agree or disagree with the following statements in rela',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "Don''t know", ".a": "Inap. (not 1-60 in q3_2_min and not 1-24 in q_3_2_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q8_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q8_2',N'q8_2',N'Q8 To what extent do you agree or disagree with the following statements in rela',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "Don''t know", ".a": "Inap. (not 1-60 in q3_2_min and not 1-24 in q_3_2_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q8_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q8_3',N'q8_3',N'Q8 To what extent do you agree or disagree with the following statements in rela',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "Don''t know", ".a": "Inap. (not 1-60 in q3_2_min and not 1-24 in q_3_2_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q8_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q8_4',N'q8_4',N'Q8 To what extent do you agree or disagree with the following statements in rela',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "Don''t know", ".a": "Inap. (not 1-60 in q3_2_min and not 1-24 in q_3_2_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q8_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q8_5',N'q8_5',N'Q8 To what extent do you agree or disagree with the following statements in rela',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "Don''t know", ".a": "Inap. (not 1-60 in q3_2_min and not 1-24 in q_3_2_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q8_5); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q9_1',N'q9_1',N'Q9. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "Don''t know", ".a": "Inap. (not 1-60 in q3_2_min and not 1-24 in q_3_2_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q9_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q9_2',N'q9_2',N'Q9. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "Don''t know", ".a": "Inap. (not 1-60 in q3_2_min and not 1-24 in q_3_2_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q9_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q9_3',N'q9_3',N'Q9. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "Don''t know", ".a": "Inap. (not 1-60 in q3_2_min and not 1-24 in q_3_2_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q9_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q9_4',N'q9_4',N'Q9. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "Don''t know", ".a": "Inap. (not 1-60 in q3_2_min and not 1-24 in q_3_2_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q9_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q9_5',N'q9_5',N'Q9. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "Don''t know", ".a": "Inap. (not 1-60 in q3_2_min and not 1-24 in q_3_2_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q9_5); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q9_6',N'q9_6',N'Q9. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "Don''t know", ".a": "Inap. (not 1-60 in q3_2_min and not 1-24 in q_3_2_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q9_6); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q9_7',N'q9_7',N'Q9. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "Don''t know", ".a": "Inap. (not 1-60 in q3_2_min and not 1-24 in q_3_2_hr)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q9_7); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q10_1',N'q10_1',N'Q10 In the past 3 months, have you seen or experienced any of the following when',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q10_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q10_2',N'q10_2',N'Q10 In the past 3 months, have you seen or experienced any of the following when',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q10_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q10_3',N'q10_3',N'Q10 In the past 3 months, have you seen or experienced any of the following when',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q10_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q10_4',N'q10_4',N'Q10 In the past 3 months, have you seen or experienced any of the following when',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q10_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q10_5',N'q10_5',N'Q10 In the past 3 months, have you seen or experienced any of the following when',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q10_5); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q10_6',N'q10_6',N'Q10 In the past 3 months, have you seen or experienced any of the following when',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q10_6); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q10_7',N'q10_7',N'Q10 In the past 3 months, have you seen or experienced any of the following when',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q10_7); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q10_8',N'q10_8',N'Q10 In the past 3 months, have you seen or experienced any of the following when',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q10_8); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q10_9',N'q10_9',N'Q10 In the past 3 months, have you seen or experienced any of the following when',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q10_9); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q10_10',N'q10_10',N'Q10 In the past 3 months, have you seen or experienced any of the following when',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q10_10); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q10_11',N'q10_11',N'Q10 In the past 3 months, have you seen or experienced any of the following when',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q10_11); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q10_12',N'q10_12',N'Q10 In the past 3 months, have you seen or experienced any of the following when',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q10_12); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q10_13',N'q10_13',N'Q10 In the past 3 months, have you seen or experienced any of the following when',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q10_13); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q11_1',N'q11_1',N'Q11 Do you do any of the following to protect your mental wellbeing when using s',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q11_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q11_2',N'q11_2',N'Q11 Do you do any of the following to protect your mental wellbeing when using s',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q11_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q11_3',N'q11_3',N'Q11 Do you do any of the following to protect your mental wellbeing when using s',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q11_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q11_4',N'q11_4',N'Q11 Do you do any of the following to protect your mental wellbeing when using s',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q11_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q11_5',N'q11_5',N'Q11 Do you do any of the following to protect your mental wellbeing when using s',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q11_5); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q11_6',N'q11_6',N'Q11 Do you do any of the following to protect your mental wellbeing when using s',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q11_6); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q11_7',N'q11_7',N'Q11 Do you do any of the following to protect your mental wellbeing when using s',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q11_7); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q11_8',N'q11_8',N'Q11 Do you do any of the following to protect your mental wellbeing when using s',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q11_8); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q11_9',N'q11_9',N'Q11 Do you do any of the following to protect your mental wellbeing when using s',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q11_9); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q11_10',N'q11_10',N'Q11 Do you do any of the following to protect your mental wellbeing when using s',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q11_10); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q11_11',N'q11_11',N'Q11 Do you do any of the following to protect your mental wellbeing when using s',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q11_11); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q12_1',N'q12_1',N'Q12 Do you think each of the following do enough to protect young people’s menta',N'{"1": "Yes, definitely", "2": "Yes, to some extent", "3": "No, not really", "4": "No, not at all", "5": "Don’t know / Prefer not to say"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q12_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q12_2',N'q12_2',N'Q12 Do you think each of the following do enough to protect young people’s menta',N'{"1": "Yes, definitely", "2": "Yes, to some extent", "3": "No, not really", "4": "No, not at all", "5": "Don’t know / Prefer not to say"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q12_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q12_3',N'q12_3',N'Q12 Do you think each of the following do enough to protect young people’s menta',N'{"1": "Yes, definitely", "2": "Yes, to some extent", "3": "No, not really", "4": "No, not at all", "5": "Don’t know / Prefer not to say"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q12_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q12_4',N'q12_4',N'Q12 Do you think each of the following do enough to protect young people’s menta',N'{"1": "Yes, definitely", "2": "Yes, to some extent", "3": "No, not really", "4": "No, not at all", "5": "Don’t know / Prefer not to say"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q12_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire');
 -- Continue youth question metadata.
 INSERT silver.eb_fl579_question_metadata(sample,target_column,source_column,question_text,response_codes,codebook_reference,verification_status) VALUES
 (N'youths',N'response_q13a',N'q13a',N'Q13a To improve the mental wellbeing of young people online, which of the follow',N'{"1": "More education in schools", "2": "Better implementation of existing rules by social media platforms", "3": "Additional age limits or restrictions", "4": "More information for parents", "5": "Better access to mental health support", "6": "More targeted information campaigns for young people", "7": "None of these", "8": "Don’t know"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q13a); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q13b_1',N'q13b_1',N'Q13b   To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q13b_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q13b_2',N'q13b_2',N'Q13b   To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q13b_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q13b_3',N'q13b_3',N'Q13b   To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q13b_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q13b_4',N'q13b_4',N'Q13b   To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q13b_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q13b_5',N'q13b_5',N'Q13b   To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q13b_5); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q13b_6',N'q13b_6',N'Q13b   To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q13b_6); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q13b_7',N'q13b_7',N'Q13b   To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q13b_7); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_q13b_8',N'q13b_8',N'Q13b   To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:q13b_8); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'youths',N'response_dx1',N'dx1',N'DX1 At what age did you start using social media?',N'{"1": "Before 10 years old", "2": "10 years old", "3": "11 years old", "4": "12 years old", "5": "13 years old", "6": "14 years old", "7": "15 years old", "8": "16 years old", "9": "17 years old", "10": "18 years old", "11": "I do not use social media", "12": "Don’t know"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:dx1); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_d8',N'd8',N'HOUSEHOLD SIZE - AGED 15+',N'{"1": "1", "100": "100", "998": "DK", "999": "Refusal"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:d8); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_d8_r',N'd8_r',N'HOUSEHOLD SIZE - AGED 15+ (RECODED)',N'{"1": "1 person", "2": "2 people", "3": "3-4 people", "4": "5+ people", "5": "Don''t know", "6": "Refuse to answer"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:d8_r); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_d9',N'd9',N'HOUSEHOLD SIZE - AGED <15',N'{"1": "1", "100": "100", "998": "DK", "999": "Refusal"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:d9); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'youths',N'response_d9_r',N'd9_r',N'HOUSEHOLD SIZE - AGED <15 (RECODED)',N'{"1": "No children under 15 years", "2": "1 child", "3": "2 children", "4": "3 children", "5": "4+ children", "6": "DK/Refusal"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (youths:d9_r); official questionnaire pending',N'confirmed by embedded variable label'),
 -- Parent question metadata begins here.
 (N'parents',N'response_scr1_1',N'scr1_1',N'SCR1. Are you the parent of at least one child aged 13 to 18 currently living in',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:scr1_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_scr1_2',N'scr1_2',N'SCR1. Are you the parent of at least one child aged 13 to 18 currently living in',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:scr1_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_scr2',N'scr2',N'SCR2. How many children aged 13 to 18 currently live in your household?',N'{"1": "One", "2": "Two", "3": "Three or more"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:scr2); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_d1',N'd1',N'AGE EXACT',N'{"30": "30 years", "60": "60 years"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:d1); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_d2',N'd2',N'GENDER',N'{"1": "Male", "2": "Female", "3": "None of the above / Non-binary / Do not recognize yourself in above categories / Prefer not to say"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:d2); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'mentioned_other_nationality',N'd3a_2',N'NATIONALITY: OTHER',N'{"0": "Not mentioned", "1": "Mentioned"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:d3a_2); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_d3c',N'd3c',N'NATIONALITY: PERMANENT RESIDENTS',N'{"1": "Yes", "2": "No", "9": "Has nationality of survey country"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:d3c); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_d4a',N'd4a',N'REGION - ALL COUNTRIES',N'{}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:d4a); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_d5',N'd5',N'EDUCATION',N'{"1": "Less than lower secondary education (including no formal education, early childhood education, primary educ) ISCED 0-1", "2": "Lower secondary education ISCED 2", "3": "Upper secondary education ISCED 3", "4": "Post-secondary non-tertiary education ISCED 4", "5": "Lower tertiary education, BA level (including short cycle tertiary education ISCED 5-6", "6": "Higher tertiary education (MA level or higher) ISCED 7-8", "10": "Don’t know / no answer"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:d5); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_d7',N'd7',N'TYPE OF COMMUNITY',N'{"1": "a rural area or village", "2": "a small or medium-sized town", "3": "a large town/city", "998": "don’t know"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:d7); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_sd1',N'sd1',N'SD1. How would you describe your child?',N'{"1": "A boy", "2": "A girl", "3": "None of the above / Non-binary / Do not recognize your child in above categories / Prefer not to say"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:sd1); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_sd2',N'sd2',N'SD2. How old is your child?',N'{"1": "13 years old", "2": "14 years old", "3": "15 years old", "4": "16 years old", "5": "17 years old", "6": "18 years old"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:sd2); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_sd3',N'sd3',N'SD3. At what age did your child get their own smartphone?',N'{"1": "Before 10 years old", "2": "10 years old", "3": "11 years old", "4": "12 years old", "5": "13 years old", "6": "14 years old", "7": "15 years old", "8": "16 years old", "9": "17 years old", "10": "18 years old", "11": "They do not have their own smartphone", "12": "I don’t remember"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:sd3); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_q1_1',N'q1_1',N'Q1. Which of the following situations, if any, have you noticed happening to you',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q1_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q1_2',N'q1_2',N'Q1. Which of the following situations, if any, have you noticed happening to you',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q1_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q1_3',N'q1_3',N'Q1. Which of the following situations, if any, have you noticed happening to you',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q1_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q1_4',N'q1_4',N'Q1. Which of the following situations, if any, have you noticed happening to you',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q1_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q1_5',N'q1_5',N'Q1. Which of the following situations, if any, have you noticed happening to you',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q1_5); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q1_6',N'q1_6',N'Q1. Which of the following situations, if any, have you noticed happening to you',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q1_6); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q1_7',N'q1_7',N'Q1. Which of the following situations, if any, have you noticed happening to you',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q1_7); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q1_8',N'q1_8',N'Q1. Which of the following situations, if any, have you noticed happening to you',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q1_8); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q1_9',N'q1_9',N'Q1. Which of the following situations, if any, have you noticed happening to you',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q1_9); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q1_10',N'q1_10',N'Q1. Which of the following situations, if any, have you noticed happening to you',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q1_10); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q1_11',N'q1_11',N'Q1. Which of the following situations, if any, have you noticed happening to you',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q1_11); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q1_12',N'q1_12',N'Q1. Which of the following situations, if any, have you noticed happening to you',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q1_12); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q1_13',N'q1_13',N'Q1. Which of the following situations, if any, have you noticed happening to you',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q1_13); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q1_14',N'q1_14',N'Q1. Which of the following situations, if any, have you noticed happening to you',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q1_14); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q2_1_hr',N'q2_1_hr',N'How much time do you estimate your child spends on screens (smartphone, computer',N'{"99": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q2_1_hr); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q2_2_hr',N'q2_2_hr',N'How much time do you estimate your child spends on screens (smartphone, computer',N'{"99": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q2_2_hr); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q2_1_min',N'q2_1_min',N'How much time do you estimate your child spends on screens (smartphone, computer',N'{"99": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q2_1_min); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q2_2_min',N'q2_2_min',N'How much time do you estimate your child spends on screens (smartphone, computer',N'{"99": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q2_2_min); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q3_1',N'q3_1',N'Q3. And, overall, would you say the amount of time your child spends [on screens',N'{"1": "Too much", "2": "About the right amount", "3": "Too little", "4": "Don’t know"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q3_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q3_2',N'q3_2',N'Q3. And, overall, would you say the amount of time your child spends [on screens',N'{"1": "Too much", "2": "About the right amount", "3": "Too little", "4": "Don’t know"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q3_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q4',N'q4',N'Q4. Overall, do you think screens have a positive or negative impact on the live',N'{"1": "Very positive impact", "2": "Rather positive impact", "3": "Neither positive nor negative impact", "4": "Rather negative impact", "5": "Very negative impact", "6": "Don’t know"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q5_1',N'q5_1',N'Q5. Are you concerned or not concerned about each of the following aspects of yo',N'{"1": "Very concerned", "2": "Fairly concerned", "3": "Not very concerned", "4": "Not concerned at all", "5": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q5_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q5_2',N'q5_2',N'Q5. Are you concerned or not concerned about each of the following aspects of yo',N'{"1": "Very concerned", "2": "Fairly concerned", "3": "Not very concerned", "4": "Not concerned at all", "5": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q5_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q5_3',N'q5_3',N'Q5. Are you concerned or not concerned about each of the following aspects of yo',N'{"1": "Very concerned", "2": "Fairly concerned", "3": "Not very concerned", "4": "Not concerned at all", "5": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q5_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q5_4',N'q5_4',N'Q5. Are you concerned or not concerned about each of the following aspects of yo',N'{"1": "Very concerned", "2": "Fairly concerned", "3": "Not very concerned", "4": "Not concerned at all", "5": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q5_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_dx1',N'dx1',N'DX1. To the best of your knowledge, does your child use social media?',N'{"1": "Yes, regularly", "2": "Yes, occasionally", "3": "No", "4": "Don’t know"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:dx1); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_q6',N'q6',N'Q6. Overall, would you say social media have a positive or negative impact on yo',N'{"1": "Very positive", "2": "Rather positive", "3": "Neither positive nor negative", "4": "Rather negative", "5": "Very negative", "6": "Don’t know", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q6); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q7_1',N'q7_1',N'Q7. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "DK", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q7_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q7_2',N'q7_2',N'Q7. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "DK", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q7_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q7_3',N'q7_3',N'Q7. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "DK", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q7_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q7_4',N'q7_4',N'Q7. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "DK", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q7_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q8_1',N'q8_1',N'Q8. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "DK", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q8_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q8_2',N'q8_2',N'Q8. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "DK", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q8_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q8_3',N'q8_3',N'Q8. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "DK", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q8_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q8_4',N'q8_4',N'Q8. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "DK", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q8_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q8_5',N'q8_5',N'Q8. To what extent do you agree or disagree with the following statements in rel',N'{"1": "Totally agree", "2": "Tend to agree", "3": "Tend to disagree", "4": "Totally disagree", "5": "DK", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q8_5); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9a_1',N'q9a_1',N'Q9a. Has your child ever come to you, or have you ever discovered, that your chi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9a_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9a_2',N'q9a_2',N'Q9a. Has your child ever come to you, or have you ever discovered, that your chi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9a_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9a_3',N'q9a_3',N'Q9a. Has your child ever come to you, or have you ever discovered, that your chi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9a_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9a_4',N'q9a_4',N'Q9a. Has your child ever come to you, or have you ever discovered, that your chi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9a_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9a_5',N'q9a_5',N'Q9a. Has your child ever come to you, or have you ever discovered, that your chi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9a_5); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9b_1',N'q9b_1',N'Q9b. What did you do when you became aware of the fact that your child had a neg',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1 in q9a.1 to q9a.3)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9b_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9b_2',N'q9b_2',N'Q9b. What did you do when you became aware of the fact that your child had a neg',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1 in q9a.1 to q9a.3)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9b_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9b_3',N'q9b_3',N'Q9b. What did you do when you became aware of the fact that your child had a neg',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1 in q9a.1 to q9a.3)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9b_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9b_4',N'q9b_4',N'Q9b. What did you do when you became aware of the fact that your child had a neg',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1 in q9a.1 to q9a.3)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9b_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9b_5',N'q9b_5',N'Q9b. What did you do when you became aware of the fact that your child had a neg',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1 in q9a.1 to q9a.3)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9b_5); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9b_6',N'q9b_6',N'Q9b. What did you do when you became aware of the fact that your child had a neg',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1 in q9a.1 to q9a.3)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9b_6); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9b_7',N'q9b_7',N'Q9b. What did you do when you became aware of the fact that your child had a neg',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1 in q9a.1 to q9a.3)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9b_7); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9b_8',N'q9b_8',N'Q9b. What did you do when you became aware of the fact that your child had a neg',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1 in q9a.1 to q9a.3)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9b_8); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9c_1',N'q9c_1',N'Q9c. In the past 3 months, has your child seen or experienced any of the followi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9c_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9c_2',N'q9c_2',N'Q9c. In the past 3 months, has your child seen or experienced any of the followi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9c_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9c_3',N'q9c_3',N'Q9c. In the past 3 months, has your child seen or experienced any of the followi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9c_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9c_4',N'q9c_4',N'Q9c. In the past 3 months, has your child seen or experienced any of the followi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9c_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9c_5',N'q9c_5',N'Q9c. In the past 3 months, has your child seen or experienced any of the followi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9c_5); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9c_6',N'q9c_6',N'Q9c. In the past 3 months, has your child seen or experienced any of the followi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9c_6); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9c_7',N'q9c_7',N'Q9c. In the past 3 months, has your child seen or experienced any of the followi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9c_7); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9c_8',N'q9c_8',N'Q9c. In the past 3 months, has your child seen or experienced any of the followi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9c_8); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9c_9',N'q9c_9',N'Q9c. In the past 3 months, has your child seen or experienced any of the followi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9c_9); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9c_10',N'q9c_10',N'Q9c. In the past 3 months, has your child seen or experienced any of the followi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9c_10); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9c_11',N'q9c_11',N'Q9c. In the past 3 months, has your child seen or experienced any of the followi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9c_11); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9c_12',N'q9c_12',N'Q9c. In the past 3 months, has your child seen or experienced any of the followi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9c_12); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q9c_13',N'q9c_13',N'Q9c. In the past 3 months, has your child seen or experienced any of the followi',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q9c_13); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q10_1',N'q10_1',N'Q10. Do you do any of the following to protect your child’s mental wellbeing whe',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q10_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q10_2',N'q10_2',N'Q10. Do you do any of the following to protect your child’s mental wellbeing whe',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q10_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q10_3',N'q10_3',N'Q10. Do you do any of the following to protect your child’s mental wellbeing whe',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q10_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q10_4',N'q10_4',N'Q10. Do you do any of the following to protect your child’s mental wellbeing whe',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q10_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q10_5',N'q10_5',N'Q10. Do you do any of the following to protect your child’s mental wellbeing whe',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q10_5); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q10_6',N'q10_6',N'Q10. Do you do any of the following to protect your child’s mental wellbeing whe',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q10_6); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q10_7',N'q10_7',N'Q10. Do you do any of the following to protect your child’s mental wellbeing whe',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q10_7); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q10_8',N'q10_8',N'Q10. Do you do any of the following to protect your child’s mental wellbeing whe',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q10_8); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q10_9',N'q10_9',N'Q10. Do you do any of the following to protect your child’s mental wellbeing whe',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q10_9); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q10_10',N'q10_10',N'Q10. Do you do any of the following to protect your child’s mental wellbeing whe',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q10_10); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q10_11',N'q10_11',N'Q10. Do you do any of the following to protect your child’s mental wellbeing whe',N'{"0": "Not Selected", "1": "Selected", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q10_11); official questionnaire pending',N'partial: item-specific meaning needs questionnaire');
 -- Continue parent question metadata.
 INSERT silver.eb_fl579_question_metadata(sample,target_column,source_column,question_text,response_codes,codebook_reference,verification_status) VALUES
 (N'parents',N'response_q11',N'q11',N'Q11. How often do you talk with your child about what they do or experience on s',N'{"1": "Every day or almost every day", "2": "Several times a week", "3": "Once or twice a week", "4": "Once or twice a month", "5": "Less often", "6": "Never", "7": "Don’t know", "9": "Inap. (not 1-2 in dx1)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q11); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q12_1',N'q12_1',N'Q12. Do you think each of the following do enough to protect young people’s ment',N'{"1": "Yes, definitely", "2": "Yes, to some extent", "3": "No, not really", "4": "No, not at all", "5": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q12_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q12_2',N'q12_2',N'Q12. Do you think each of the following do enough to protect young people’s ment',N'{"1": "Yes, definitely", "2": "Yes, to some extent", "3": "No, not really", "4": "No, not at all", "5": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q12_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q12_3',N'q12_3',N'Q12. Do you think each of the following do enough to protect young people’s ment',N'{"1": "Yes, definitely", "2": "Yes, to some extent", "3": "No, not really", "4": "No, not at all", "5": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q12_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q12_4',N'q12_4',N'Q12. Do you think each of the following do enough to protect young people’s ment',N'{"1": "Yes, definitely", "2": "Yes, to some extent", "3": "No, not really", "4": "No, not at all", "5": "DK"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q12_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q13_1',N'q13_1',N'Q13.1. To improve the mental wellbeing of young people online, which of the foll',N'{"1": "More education in schools", "2": "Better implementation of existing rules by social media platforms", "3": "Additional age limits or restrictions", "4": "More information for parents", "5": "Better access to mental health support", "6": "More targeted information campaigns for young people", "7": "None of these", "8": "Don’t know"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q13_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q13_2_1',N'q13_2_1',N'Q13.2. To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q13_2_1); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q13_2_2',N'q13_2_2',N'Q13.2. To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q13_2_2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q13_2_3',N'q13_2_3',N'Q13.2. To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q13_2_3); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q13_2_4',N'q13_2_4',N'Q13.2. To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q13_2_4); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q13_2_5',N'q13_2_5',N'Q13.2. To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q13_2_5); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q13_2_6',N'q13_2_6',N'Q13.2. To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q13_2_6); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q13_2_7',N'q13_2_7',N'Q13.2. To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q13_2_7); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_q13_2_8',N'q13_2_8',N'Q13.2. To improve the mental wellbeing of young people online, which of the foll',N'{"0": "Not Selected", "1": "Selected"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:q13_2_8); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_dx2',N'dx2',N'DX2. To the best of your knowledge, at what age did your child start using socia',N'{"1": "Before 10 years old", "2": "10 years old", "3": "11 years old", "4": "12 years old", "5": "13 years old", "6": "14 years old", "7": "15 years old", "8": "16 years old", "9": "17 years old", "10": "18 years old", "11": "My child does not use social media", "12": "Don’t know"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:dx2); official questionnaire pending',N'partial: item-specific meaning needs questionnaire'),
 (N'parents',N'response_d6a',N'd6a',N'D6a - Regarding your current occupation, would you say you are...?',N'{"1": "Self-employed", "2": "An employee", "3": "A manual worker", "4": "Without a professional activity", "999": "Refusal"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:d6a); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_d6b',N'd6b',N'D6b - Would you say you are self-employed?',N'{"1": "A farmer, forester, fisher", "2": "An owner of shop, craftsperson", "3": "A professional (lawyer, medical practitioner, accountant, architect…)", "4": "A manager of a company", "5": "Other", "999": "Refusal", ".a": "Inap. (not 1 in d6a)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:d6b); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_d6c',N'd6c',N'D6c - Would you say you are an employee?',N'{"1": "A professional (employed doctor, lawyer, accountant, architect, …)", "2": "A general manager, director or top manager", "3": "A middle manager", "4": "A civil servant", "5": "An office clerk", "6": "Another type of employee (sales representative, nurse, …)", "7": "Other", "999": "Refusal", ".a": "Inap. (not 2 in d6a)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:d6c); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_d6d',N'd6d',N'D6d - Would you say you are a manual worker?',N'{"1": "A supervisor (team manager, …)", "2": "A skilled manual worker", "3": "A manual worker", "4": "Other", "999": "Refusal", ".a": "Inap. (not 3 in d6a)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:d6d); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_d6e',N'd6e',N'D6e - Would you say you are without a professional activity?',N'{"1": "Looking after the home", "2": "A student (full-time)", "3": "Retired", "4": "Seeking a job", "5": "Other", "999": "Refusal", ".a": "Inap. (not 4 in d6a)"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:d6e); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_d8',N'd8',N'HOUSEHOLD SIZE - AGED 15+',N'{"1": "1", "99": "99", "998": "DK", "999": "Refusal"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:d8); official questionnaire pending',N'confirmed by embedded variable label'),
 (N'parents',N'response_d9',N'd9',N'HOUSEHOLD SIZE - AGED <15',N'{"1": "1", "62": "62", "998": "DK", "999": "Refusal"}',N'sql/bronze/flash_eurobarometer_579/columns.csv (parents:d9); official questionnaire pending',N'confirmed by embedded variable label');
 -- Partial stems are provenance in columns.csv, not verified full questions.
 -- Never expose one as a complete reporting question.
 UPDATE silver.eb_fl579_question_metadata
 SET question_text = NULL,
     verification_status = N'unverified: full item wording or battery linkage requires codebook'
 WHERE verification_status LIKE N'partial%';
 -- Volume B Q3b/Q7 and parent Q6 headings are single questions. The Q3b
 -- component labels and q3_2_r band independently confirm social-media use.
 UPDATE silver.eb_fl579_question_metadata
 SET question_text=N'Q3b. On a typical day (from Monday to Friday), how much time on average do you think you spend on screens, for each of the following? Using social media',
     verification_status=N'verified: youth Volume B Q3b plus q3_2 component/band labels'
 WHERE sample=N'youths' AND source_column IN (N'q3_2_hr',N'q3_2_min',N'q3_2_r');
 UPDATE silver.eb_fl579_question_metadata
 SET question_text=N'Q7. Overall, would you say social media have a positive or negative impact on your mental wellbeing (for example your mood, stress levels or how you feel about yourself)?',
     verification_status=N'verified: youth Volume B Q7 and source stem'
 WHERE sample=N'youths' AND source_column=N'q7';
 UPDATE silver.eb_fl579_question_metadata
 SET question_text=N'Q6. Overall, would you say social media have a positive or negative impact on your child''s mental wellbeing (for example their mood, stress levels or self-esteem)?',
     verification_status=N'verified: parent Volume B Q6 and source stem'
 WHERE sample=N'parents' AND source_column=N'q6';
 -- Verified against the English basic bilingual questionnaires (ZA9166).
 -- Retain response_codes from the embedded Stata labels, including inapplicable codes.
 UPDATE m SET question_text=v.question_text,
     verification_status=N'verified: official English questionnaire and item',
     codebook_reference=CONCAT(CASE m.sample WHEN N'youths' THEN N'ZA9166_bq_youths(1).pdf' ELSE N'ZA9166_bq_parents(1).pdf' END, N'; ', m.codebook_reference)
 FROM silver.eb_fl579_question_metadata AS m
 JOIN (VALUES
    (N'youths', N'sd1', N'SD1. How would you describe yourself?'),
    (N'parents', N'sd1', N'SD1. How would you describe your child?'),
    (N'youths', N'sd2', N'SD2. How old are you?'),
    (N'parents', N'sd2', N'SD2. How old is your child?'),
    (N'youths', N'sd3', N'SD3. At what age did you get your own smartphone?'),
    (N'parents', N'sd3', N'SD3. At what age did your child get their own smartphone?'),
    (N'youths', N'd3c', N'D3c. Are you a permanent resident of [COUNTRY]?'),
    (N'parents', N'd3c', N'D3c. Are you a permanent resident of [COUNTRY]?'),
    (N'youths', N'd4a', N'D4a. In which region do you live?'),
    (N'parents', N'd4a', N'D4a. In which region do you live?'),
    (N'youths', N'd7', N'D7. Would you say you live in a rural area or village, a small or medium-sized town, or a large town/city?'),
    (N'parents', N'd7', N'D7. Would you say you live in a rural area or village, a small or medium-sized town, or a large town/city?'),
    (N'youths', N'd8', N'D8. How many people aged 15 years or more live in your household, yourself included?'),
    (N'parents', N'd8', N'D8. How many people aged 15 years or more live in your household, yourself included?'),
    (N'youths', N'd9', N'D9. How many children under the age of 15 live in your household?'),
    (N'parents', N'd9', N'D9. How many children under the age of 15 live in your household?'),
    (N'youths', N'd3a_2', N'D3a. What is your nationality or nationalities if you hold more than one? — Other nationality'),
    (N'parents', N'd3a_2', N'D3a. What is your nationality or nationalities if you hold more than one? — Other nationality'),
    (N'youths', N'sd4new', N'SD4. What is your current school situation?'),
    (N'parents', N'd1', N'D1. How old are you?'),
    (N'parents', N'd2', N'D2. How would you describe yourself?'),
    (N'parents', N'd5', N'D5. What is the highest level of education you have successfully completed?'),
    (N'parents', N'd6a', N'D6a. Regarding your current occupation, would you say you are...?'),
    (N'parents', N'd6b', N'D6b. Would you say you are self-employed?'),
    (N'parents', N'd6c', N'D6c. Would you say you are an employee?'),
    (N'parents', N'd6d', N'D6d. Would you say you are a manual worker?'),
    (N'parents', N'd6e', N'D6e. Would you say you are without a professional activity?'),
    (N'youths', N'q1_1', N'Q1. Which of the following situations, if any, have happened to you in the past 30 days? — Not having enough time to meet friends in person'),
    (N'youths', N'q1_2', N'Q1. Which of the following situations, if any, have happened to you in the past 30 days? - Not having enough time to spend with your family'),
    (N'youths', N'q1_3', N'Q1. Which of the following situations, if any, have happened to you in the past 30 days? - Not having enough time for your hobbies (for example sports, music, reading or other activities you enjoy)'),
    (N'youths', N'q1_4', N'Q1. Which of the following situations, if any, have happened to you in the past 30 days? — Not having enough time for physical exercise'),
    (N'youths', N'q1_5', N'Q1. Which of the following situations, if any, have happened to you in the past 30 days? — Finding it hard to concentrate or stay focused'),
    (N'youths', N'q1_6', N'Q1. Which of the following situations, if any, have happened to you in the past 30 days? — Feeling very tired or overwhelmed'),
    (N'youths', N'q1_7', N'Q1. Which of the following situations, if any, have happened to you in the past 30 days? - Pain in your back, neck or wrists'),
    (N'youths', N'q1_8', N'Q1. Which of the following situations, if any, have happened to you in the past 30 days? — Tired eyes'),
    (N'youths', N'q1_9', N'Q1. Which of the following situations, if any, have happened to you in the past 30 days? — Headaches'),
    (N'youths', N'q1_10', N'Q1. Which of the following situations, if any, have happened to you in the past 30 days? - Problems sleeping (for example difficulty falling asleep or not sleeping well)'),
    (N'youths', N'q1_11', N'Q1. Which of the following situations, if any, have happened to you in the past 30 days? - Eating less healthily than usual (for example skipping meals or eating more unhealthy food)'),
    (N'youths', N'q1_12', N'Q1. Which of the following situations, if any, have happened to you in the past 30 days? — Using substances (such as tobacco or nicotine products, alcohol or drugs)'),
    (N'youths', N'q1_13', N'Q1. Which of the following situations, if any, have happened to you in the past 30 days? — None of the above'),
    (N'youths', N'q1_14', N'Q1. Which of the following situations, if any, have happened to you in the past 30 days? — Don''t know'),
    (N'youths', N'q2_1_hr', N'Q2a. How much time on average do you think you spend on screens (smartphone, computer, tablet, TV, gaming console included) in total? — On a typical school day — number of hours'),
    (N'youths', N'q2_1_min', N'Q2a. How much time on average do you think you spend on screens (smartphone, computer, tablet, TV, gaming console included) in total? — On a typical school day — number of minutes'),
    (N'youths', N'q2_2_hr', N'Q2a. How much time on average do you think you spend on screens (smartphone, computer, tablet, TV, gaming console included) in total? — During the weekend (Saturday or Sunday) — number of hours'),
    (N'youths', N'q2_2_min', N'Q2a. How much time on average do you think you spend on screens (smartphone, computer, tablet, TV, gaming console included) in total? — During the weekend (Saturday or Sunday) — number of minutes'),
    (N'parents', N'q1_1', N'Q1. Which of the following situations, if any, have you noticed happening to your child in the past 30 days? — Not having enough time to meet friends in person'),
    (N'parents', N'q1_2', N'Q1. Which of the following situations, if any, have you noticed happening to your child in the past 30 days? — Not having enough time to spend with family'),
    (N'parents', N'q1_3', N'Q1. Which of the following situations, if any, have you noticed happening to your child in the past 30 days? — Not having enough time for hobbies'),
    (N'parents', N'q1_4', N'Q1. Which of the following situations, if any, have you noticed happening to your child in the past 30 days? — Not having enough time for physical exercise'),
    (N'parents', N'q1_5', N'Q1. Which of the following situations, if any, have you noticed happening to your child in the past 30 days? — Finding it hard to concentrate or stay focused'),
    (N'parents', N'q1_6', N'Q1. Which of the following situations, if any, have you noticed happening to your child in the past 30 days? — Feeling very tired or overwhelmed'),
    (N'parents', N'q1_7', N'Q1. Which of the following situations, if any, have you noticed happening to your child in the past 30 days? — Pain in back, neck or wrists'),
    (N'parents', N'q1_8', N'Q1. Which of the following situations, if any, have you noticed happening to your child in the past 30 days? — Tired eyes'),
    (N'parents', N'q1_9', N'Q1. Which of the following situations, if any, have you noticed happening to your child in the past 30 days? — Headaches'),
    (N'parents', N'q1_10', N'Q1. Which of the following situations, if any, have you noticed happening to your child in the past 30 days? — Problems sleeping'),
    (N'parents', N'q1_11', N'Q1. Which of the following situations, if any, have you noticed happening to your child in the past 30 days? — Eating less healthily than usual'),
    (N'parents', N'q1_12', N'Q1. Which of the following situations, if any, have you noticed happening to your child in the past 30 days? — Using substances (such as tobacco or nicotine products, alcohol or drugs)'),
    (N'parents', N'q1_13', N'Q1. Which of the following situations, if any, have you noticed happening to your child in the past 30 days? — None of the above'),
    (N'parents', N'q1_14', N'Q1. Which of the following situations, if any, have you noticed happening to your child in the past 30 days? — Don''t know'),
    (N'parents', N'q2_1_hr', N'Q2. How much time do you estimate your child spends on screens (smartphone, computer, tablet, TV, gaming console included) in total? — On a typical school day — number of hours'),
    (N'parents', N'q2_1_min', N'Q2. How much time do you estimate your child spends on screens (smartphone, computer, tablet, TV, gaming console included) in total? — On a typical school day — number of minutes'),
    (N'parents', N'q2_2_hr', N'Q2. How much time do you estimate your child spends on screens (smartphone, computer, tablet, TV, gaming console included) in total? — During the weekend (Saturday or Sunday) — number of hours'),
    (N'parents', N'q2_2_min', N'Q2. How much time do you estimate your child spends on screens (smartphone, computer, tablet, TV, gaming console included) in total? — During the weekend (Saturday or Sunday) — number of minutes'),
    (N'youths', N'q3_1_hr', N'Q3. On a typical day (from Monday to Friday), how much time on average do you think you spend on screens, for each of the following? — School purposes or homework — number of hours'),
    (N'youths', N'q3_1_min', N'Q3. On a typical day (from Monday to Friday), how much time on average do you think you spend on screens, for each of the following? — School purposes or homework — number of minutes'),
    (N'youths', N'q3_2_hr', N'Q3. On a typical day (from Monday to Friday), how much time on average do you think you spend on screens, for each of the following? — Using social media — number of hours'),
    (N'youths', N'q3_2_min', N'Q3. On a typical day (from Monday to Friday), how much time on average do you think you spend on screens, for each of the following? — Using social media — number of minutes'),
    (N'youths', N'q3_3_hr', N'Q3. On a typical day (from Monday to Friday), how much time on average do you think you spend on screens, for each of the following? — Using messaging apps — number of hours'),
    (N'youths', N'q3_3_min', N'Q3. On a typical day (from Monday to Friday), how much time on average do you think you spend on screens, for each of the following? — Using messaging apps — number of minutes'),
    (N'youths', N'q3_4_hr', N'Q3. On a typical day (from Monday to Friday), how much time on average do you think you spend on screens, for each of the following? — Watching TV / videos / streaming — number of hours'),
    (N'youths', N'q3_4_min', N'Q3. On a typical day (from Monday to Friday), how much time on average do you think you spend on screens, for each of the following? — Watching TV / videos / streaming — number of minutes'),
    (N'youths', N'q3_5_hr', N'Q3. On a typical day (from Monday to Friday), how much time on average do you think you spend on screens, for each of the following? — Gaming — number of hours'),
    (N'youths', N'q3_5_min', N'Q3. On a typical day (from Monday to Friday), how much time on average do you think you spend on screens, for each of the following? — Gaming — number of minutes'),
    (N'youths', N'q4_1', N'Q4. And, overall, would you say the amount of time you spend [on screens/on social media] per day is too much, about the right amount, too little, or unknown? — On screens'),
    (N'youths', N'q4_2', N'Q4. And, overall, would you say the amount of time you spend [on screens/on social media] per day is too much, about the right amount, too little, or unknown? — On social media'),
    (N'youths', N'q5', N'Q5. Overall, do you think screens have a positive or negative impact on the lives of young people your age?'),
    (N'youths', N'q6a', N'Q6a. What are the main reasons why you use social media? Firstly?'),
    (N'youths', N'q6b_1', N'Q6b. And for which other reasons do you use social media? — Staying in contact with friends or family'),
    (N'youths', N'q6b_2', N'Q6b. And for which other reasons do you use social media? — Entertainment'),
    (N'youths', N'q6b_3', N'Q6b. And for which other reasons do you use social media? — Following the content of influencers or creators'),
    (N'youths', N'q6b_4', N'Q6b. And for which other reasons do you use social media? — Following news or gathering information'),
    (N'youths', N'q6b_5', N'Q6b. And for which other reasons do you use social media? — Expressing myself or sharing content'),
    (N'youths', N'q6b_6', N'Q6b. And for which other reasons do you use social media? — Participating in online group discussions'),
    (N'youths', N'q6b_7', N'Q6b. And for which other reasons do you use social media? — Getting likes, comments or followers'),
    (N'youths', N'q6b_8', N'Q6b. And for which other reasons do you use social media? — Meeting new people'),
    (N'youths', N'q6b_9', N'Q6b. And for which other reasons do you use social media? — I have nothing else to do'),
    (N'youths', N'q6b_10', N'Q6b. And for which other reasons do you use social media? — Don''t know'),
    (N'youths', N'q7', N'Q7. Overall, would you say social media have a positive or negative impact on your mental wellbeing (for example your mood, stress levels or how you feel about yourself)?'),
    (N'youths', N'q8_1', N'Q8. To what extent do you agree or disagree with the following statements in relation to your use of social media? — Social media help me feel connected to others'),
    (N'youths', N'q8_2', N'Q8. To what extent do you agree or disagree with the following statements in relation to your use of social media? — Social media put me in a better mood'),
    (N'youths', N'q8_3', N'Q8. To what extent do you agree or disagree with the following statements in relation to your use of social media? — Social media help me express myself'),
    (N'youths', N'q8_4', N'Q8. To what extent do you agree or disagree with the following statements in relation to your use of social media? — Social media help me feel more confident'),
    (N'youths', N'q8_5', N'Q8. To what extent do you agree or disagree with the following statements in relation to your use of social media? — I learn a lot on social media'),
    (N'youths', N'q9_1', N'Q9. To what extent do you agree or disagree with the following statements in relation to your use of social media? — I often feel stressed or anxious because of social media'),
    (N'youths', N'q9_2', N'Q9. To what extent do you agree or disagree with the following statements in relation to your use of social media? — When using social media, I tend to compare myself to others'),
    (N'youths', N'q9_3', N'Q9. To what extent do you agree or disagree with the following statements in relation to your use of social media? — I worry I will miss out if I''m not online'),
    (N'youths', N'q9_4', N'Q9. To what extent do you agree or disagree with the following statements in relation to your use of social media? — I have difficulty concentrating because of social media'),
    (N'youths', N'q9_5', N'Q9. To what extent do you agree or disagree with the following statements in relation to your use of social media? — I often feel left out when participating in online discussions'),
    (N'youths', N'q9_6', N'Q9. To what extent do you agree or disagree with the following statements in relation to your use of social media? — I find it hard to fall asleep because of social media'),
    (N'youths', N'q9_7', N'Q9. To what extent do you agree or disagree with the following statements in relation to your use of social media? — I often feel sad because of social media'),
    (N'youths', N'q10_1', N'Q10. In the past 3 months, have you seen or experienced any of the following when using social media? — Cyberbullying or harassment'),
    (N'youths', N'q10_2', N'Q10. In the past 3 months, have you seen or experienced any of the following when using social media? — Pressure to follow certain body standards'),
    (N'youths', N'q10_3', N'Q10. In the past 3 months, have you seen or experienced any of the following when using social media? — Pressure on how to look or what to buy'),
    (N'youths', N'q10_4', N'Q10. In the past 3 months, have you seen or experienced any of the following when using social media? — Pressure to share intimate pictures'),
    (N'youths', N'q10_5', N'Q10. In the past 3 months, have you seen or experienced any of the following when using social media? — Unwanted sexualised content'),
    (N'youths', N'q10_6', N'Q10. In the past 3 months, have you seen or experienced any of the following when using social media? — Unwanted violent content'),
    (N'youths', N'q10_7', N'Q10. In the past 3 months, have you seen or experienced any of the following when using social media? — Hate speech'),
    (N'youths', N'q10_8', N'Q10. In the past 3 months, have you seen or experienced any of the following when using social media? — False or misleading information'),
    (N'youths', N'q10_9', N'Q10. In the past 3 months, have you seen or experienced any of the following when using social media? — AI-generated content that was hard to recognise'),
    (N'youths', N'q10_10', N'Q10. In the past 3 months, have you seen or experienced any of the following when using social media? — Promotion of gambling'),
    (N'youths', N'q10_11', N'Q10. In the past 3 months, have you seen or experienced any of the following when using social media? — Promotion of unhealthy products (such as alcohol and unhealthy food products)'),
    (N'youths', N'q10_12', N'Q10. In the past 3 months, have you seen or experienced any of the following when using social media? — None of these'),
    (N'youths', N'q10_13', N'Q10. In the past 3 months, have you seen or experienced any of the following when using social media? — Don''t know'),
    (N'youths', N'q11_1', N'Q11. Do you do any of the following to protect your mental wellbeing when using social media? — Limit my time online'),
    (N'youths', N'q11_2', N'Q11. Do you do any of the following to protect your mental wellbeing when using social media? — Take breaks from social media'),
    (N'youths', N'q11_3', N'Q11. Do you do any of the following to protect your mental wellbeing when using social media? — Report harmful content or accounts'),
    (N'youths', N'q11_4', N'Q11. Do you do any of the following to protect your mental wellbeing when using social media? — Talk to a parent, teacher or another adult'),
    (N'youths', N'q11_5', N'Q11. Do you do any of the following to protect your mental wellbeing when using social media? — Seek professional help like a school counsellor or psychologist'),
    (N'youths', N'q11_6', N'Q11. Do you do any of the following to protect your mental wellbeing when using social media? — Turn off or delete apps'),
    (N'youths', N'q11_7', N'Q11. Do you do any of the following to protect your mental wellbeing when using social media? — Limit notifications'),
    (N'youths', N'q11_8', N'Q11. Do you do any of the following to protect your mental wellbeing when using social media? — Use screen-time tools'),
    (N'youths', N'q11_9', N'Q11. Do you do any of the following to protect your mental wellbeing when using social media? — Other'),
    (N'youths', N'q11_10', N'Q11. Do you do any of the following to protect your mental wellbeing when using social media? — No, I do not do anything'),
    (N'youths', N'q11_11', N'Q11. Do you do any of the following to protect your mental wellbeing when using social media? — Don''t know'),
    (N'youths', N'q12_1', N'Q12. Do you think each of the following do enough to protect young people''s mental wellbeing online? — Parents or relatives'),
    (N'youths', N'q12_2', N'Q12. Do you think each of the following do enough to protect young people''s mental wellbeing online? — Schools or teachers'),
    (N'youths', N'q12_3', N'Q12. Do you think each of the following do enough to protect young people''s mental wellbeing online? — Social media platforms'),
    (N'youths', N'q12_4', N'Q12. Do you think each of the following do enough to protect young people''s mental wellbeing online? — Public authorities'),
    (N'youths', N'q13a', N'Q13a. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? Firstly?'),
    (N'youths', N'q13b_1', N'Q13b. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — More education in schools'),
    (N'youths', N'q13b_2', N'Q13b. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — Better implementation of existing rules by social media platforms'),
    (N'youths', N'q13b_3', N'Q13b. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — Additional age limits or restrictions'),
    (N'youths', N'q13b_4', N'Q13b. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — More information for parents'),
    (N'youths', N'q13b_5', N'Q13b. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — Better access to mental health support'),
    (N'youths', N'q13b_6', N'Q13b. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — More targeted information campaigns for young people'),
    (N'youths', N'q13b_7', N'Q13b. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — None of these'),
    (N'youths', N'q13b_8', N'Q13b. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — Don''t know'),
    (N'youths', N'dx1', N'DX1. At what age did you start using social media?'),
    (N'parents', N'q3_1', N'Q3. And, overall, would you say the amount of time your child spends [on screens/on social media] per day is too much, about the right amount, too little, or unknown? — On screens'),
    (N'parents', N'q3_2', N'Q3. And, overall, would you say the amount of time your child spends [on screens/on social media] per day is too much, about the right amount, too little, or unknown? — On social media'),
    (N'parents', N'q4', N'Q4. Overall, do you think screens have a positive or negative impact on the lives of young people of your child''s age?'),
    (N'parents', N'q5_1', N'Q5. Are you concerned or not concerned about each of the following aspects of your child''s screen use? — Risk of exposure to harmful or inappropriate content online'),
    (N'parents', N'q5_2', N'Q5. Are you concerned or not concerned about each of the following aspects of your child''s screen use? — Impact of screen use on sleep'),
    (N'parents', N'q5_3', N'Q5. Are you concerned or not concerned about each of the following aspects of your child''s screen use? — Impact of screen use on school performance'),
    (N'parents', N'q5_4', N'Q5. Are you concerned or not concerned about each of the following aspects of your child''s screen use? — Risk of being contacted by strangers online'),
    (N'parents', N'dx1', N'DX1. To the best of your knowledge, does your child use social media?'),
    (N'parents', N'q6', N'Q6. Overall, would you say social media have a positive or negative impact on your child''s mental wellbeing (for example their mood, stress levels or self-esteem)?'),
    (N'parents', N'q7_1', N'Q7. To what extent do you agree or disagree with the following statements in relation to your child''s use of social media? — Social media help my child feel connected to others'),
    (N'parents', N'q7_2', N'Q7. To what extent do you agree or disagree with the following statements in relation to your child''s use of social media? — My child seems to be in a better mood when using social media'),
    (N'parents', N'q7_3', N'Q7. To what extent do you agree or disagree with the following statements in relation to your child''s use of social media? — Social media help my child express themselves'),
    (N'parents', N'q7_4', N'Q7. To what extent do you agree or disagree with the following statements in relation to your child''s use of social media? — My child learns a lot on social media'),
    (N'parents', N'q8_1', N'Q8. To what extent do you agree or disagree with the following statements in relation to your child''s use of social media? — My child often feels stressed or anxious because of social media'),
    (N'parents', N'q8_2', N'Q8. To what extent do you agree or disagree with the following statements in relation to your child''s use of social media? — When using social media, my child tends to compare themselves to others'),
    (N'parents', N'q8_3', N'Q8. To what extent do you agree or disagree with the following statements in relation to your child''s use of social media? — My child worries they will miss out if they are not online all the time'),
    (N'parents', N'q8_4', N'Q8. To what extent do you agree or disagree with the following statements in relation to your child''s use of social media? — My child has difficulty concentrating because of social media'),
    (N'parents', N'q8_5', N'Q8. To what extent do you agree or disagree with the following statements in relation to your child''s use of social media? — My child finds it hard to fall asleep because of social media'),
    (N'parents', N'q9a_1', N'Q9a. Has your child ever come to you, or have you ever discovered, that your child had a negative experience online? — Yes, my child told me about it'),
    (N'parents', N'q9a_2', N'Q9a. Has your child ever come to you, or have you ever discovered, that your child had a negative experience online? — Yes, someone else told me about it'),
    (N'parents', N'q9a_3', N'Q9a. Has your child ever come to you, or have you ever discovered, that your child had a negative experience online? — Yes, I discovered it myself'),
    (N'parents', N'q9a_4', N'Q9a. Has your child ever come to you, or have you ever discovered, that your child had a negative experience online? — No'),
    (N'parents', N'q9a_5', N'Q9a. Has your child ever come to you, or have you ever discovered, that your child had a negative experience online? — Don''t know'),
    (N'parents', N'q9b_1', N'Q9b. What did you do when you became aware of the fact that your child had a negative experience online? — I discussed the situation with my child'),
    (N'parents', N'q9b_2', N'Q9b. What did you do when you became aware of the fact that your child had a negative experience online? — I adjusted rules or supervision of online activities'),
    (N'parents', N'q9b_3', N'Q9b. What did you do when you became aware of the fact that your child had a negative experience online? — I reported the issue to the platform or website'),
    (N'parents', N'q9b_4', N'Q9b. What did you do when you became aware of the fact that your child had a negative experience online? — I contacted a public authority'),
    (N'parents', N'q9b_5', N'Q9b. What did you do when you became aware of the fact that your child had a negative experience online? — I sought advice from friends, family or professionals'),
    (N'parents', N'q9b_6', N'Q9b. What did you do when you became aware of the fact that your child had a negative experience online? — I did nothing in particular'),
    (N'parents', N'q9b_7', N'Q9b. What did you do when you became aware of the fact that your child had a negative experience online? — Other'),
    (N'parents', N'q9b_8', N'Q9b. What did you do when you became aware of the fact that your child had a negative experience online? — Don''t know'),
    (N'parents', N'q9c_1', N'Q9c. In the past 3 months, has your child seen or experienced any of the following when using social media? — Cyberbullying or harassment'),
    (N'parents', N'q9c_2', N'Q9c. In the past 3 months, has your child seen or experienced any of the following when using social media? — Pressure to follow certain body standards'),
    (N'parents', N'q9c_3', N'Q9c. In the past 3 months, has your child seen or experienced any of the following when using social media? — Pressure on how to look or what to buy'),
    (N'parents', N'q9c_4', N'Q9c. In the past 3 months, has your child seen or experienced any of the following when using social media? — Pressure to share intimate pictures'),
    (N'parents', N'q9c_5', N'Q9c. In the past 3 months, has your child seen or experienced any of the following when using social media? — Unwanted sexualised content'),
    (N'parents', N'q9c_6', N'Q9c. In the past 3 months, has your child seen or experienced any of the following when using social media? — Unwanted violent content'),
    (N'parents', N'q9c_7', N'Q9c. In the past 3 months, has your child seen or experienced any of the following when using social media? — Hate speech'),
    (N'parents', N'q9c_8', N'Q9c. In the past 3 months, has your child seen or experienced any of the following when using social media? — False or misleading information'),
    (N'parents', N'q9c_9', N'Q9c. In the past 3 months, has your child seen or experienced any of the following when using social media? — AI-generated content that was hard to recognise'),
    (N'parents', N'q9c_10', N'Q9c. In the past 3 months, has your child seen or experienced any of the following when using social media? — Promotion of gambling'),
    (N'parents', N'q9c_11', N'Q9c. In the past 3 months, has your child seen or experienced any of the following when using social media? — Promotion of unhealthy products (such as alcohol and unhealthy food products)'),
    (N'parents', N'q9c_12', N'Q9c. In the past 3 months, has your child seen or experienced any of the following when using social media? — None of these'),
    (N'parents', N'q9c_13', N'Q9c. In the past 3 months, has your child seen or experienced any of the following when using social media? — Don''t know'),
    (N'parents', N'q10_1', N'Q10. Do you do any of the following to protect your child''s mental wellbeing when they use social media? — Limit their time online'),
    (N'parents', N'q10_2', N'Q10. Do you do any of the following to protect your child''s mental wellbeing when they use social media? — Encourage them to take breaks from social media'),
    (N'parents', N'q10_3', N'Q10. Do you do any of the following to protect your child''s mental wellbeing when they use social media? — Report harmful content or accounts'),
    (N'parents', N'q10_4', N'Q10. Do you do any of the following to protect your child''s mental wellbeing when they use social media? — Talk to them about their experiences online'),
    (N'parents', N'q10_5', N'Q10. Do you do any of the following to protect your child''s mental wellbeing when they use social media? — Seek professional help like a school counsellor or psychologist'),
    (N'parents', N'q10_6', N'Q10. Do you do any of the following to protect your child''s mental wellbeing when they use social media? — Turn off or delete apps'),
    (N'parents', N'q10_7', N'Q10. Do you do any of the following to protect your child''s mental wellbeing when they use social media? — Limit notifications on their devices'),
    (N'parents', N'q10_8', N'Q10. Do you do any of the following to protect your child''s mental wellbeing when they use social media? — Use screen-time or parental control tools'),
    (N'parents', N'q10_9', N'Q10. Do you do any of the following to protect your child''s mental wellbeing when they use social media? — Other'),
    (N'parents', N'q10_10', N'Q10. Do you do any of the following to protect your child''s mental wellbeing when they use social media? — Nothing in particular'),
    (N'parents', N'q10_11', N'Q10. Do you do any of the following to protect your child''s mental wellbeing when they use social media? — Don''t know'),
    (N'parents', N'q11', N'Q11. How often do you talk with your child about what they do or experience on social media?'),
    (N'parents', N'q12_1', N'Q12. Do you think each of the following do enough to protect young people''s mental wellbeing online? — Parents or relatives'),
    (N'parents', N'q12_2', N'Q12. Do you think each of the following do enough to protect young people''s mental wellbeing online? — Schools or teachers'),
    (N'parents', N'q12_3', N'Q12. Do you think each of the following do enough to protect young people''s mental wellbeing online? — Social media platforms'),
    (N'parents', N'q12_4', N'Q12. Do you think each of the following do enough to protect young people''s mental wellbeing online? — Public authorities'),
    (N'parents', N'q13_1', N'Q13.1. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? Firstly?'),
    (N'parents', N'q13_2_1', N'Q13.2. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — More education in schools'),
    (N'parents', N'q13_2_2', N'Q13.2. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — Better implementation of existing rules by social media platforms'),
    (N'parents', N'q13_2_3', N'Q13.2. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — Additional age limits or restrictions'),
    (N'parents', N'q13_2_4', N'Q13.2. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — More information for parents'),
    (N'parents', N'q13_2_5', N'Q13.2. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — Better access to mental health support'),
    (N'parents', N'q13_2_6', N'Q13.2. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — More targeted information campaigns for young people'),
    (N'parents', N'q13_2_7', N'Q13.2. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — None of these'),
    (N'parents', N'q13_2_8', N'Q13.2. To improve the mental wellbeing of young people online, which of the following actions do you think is most effective? And then? — Don''t know'),
    (N'parents', N'dx2', N'DX2. To the best of your knowledge, at what age did your child start using social media?')
 ) AS v(sample,source_column,question_text)
   ON m.sample=v.sample AND m.source_column=v.source_column;
 -- Questionnaire wording also applies to derived response/interval fields;
 -- their exact derived categories remain governed by the embedded response codes.
 UPDATE m SET question_text=q.question_text,
     verification_status=N'verified: questionnaire wording; derived response categories from source labels',
     codebook_reference=CONCAT(N'ZA9166_bq_youths(1).pdf; ',m.codebook_reference)
 FROM silver.eb_fl579_question_metadata AS m
 JOIN (VALUES
    (N'q2_1', N'Q2a. How much time on average do you think you spend on screens in total on a typical school day?'),
    (N'q2_2', N'Q2a. How much time on average do you think you spend on screens in total during the weekend (Saturday or Sunday)?'),
    (N'q2_1_r', N'Q2a. How much time on average do you think you spend on screens in total on a typical school day?'),
    (N'q2_2_r', N'Q2a. How much time on average do you think you spend on screens in total during the weekend (Saturday or Sunday)?'),
    (N'q3_1_r', N'Q3. Time spent on screens for school purposes or homework on a typical day (from Monday to Friday)?'),
    (N'q3_2_r', N'Q3. Time spent using social media on a typical day (from Monday to Friday)?'),
    (N'q3_3_r', N'Q3. Time spent using messaging apps on a typical day (from Monday to Friday)?'),
    (N'q3_4_r', N'Q3. Time spent watching TV / videos / streaming on a typical day (from Monday to Friday)?'),
    (N'q3_5_r', N'Q3. Time spent gaming on a typical day (from Monday to Friday)?'),
    (N'd8_r', N'D8. How many people aged 15 years or more live in your household, yourself included?'),
    (N'd9_r', N'D9. How many children under the age of 15 live in your household?')
 ) AS q(source_column,question_text) ON m.sample=N'youths' AND m.source_column=q.source_column;
 -- Publish both samples and their audit records together.
 COMMIT TRANSACTION;
 SELECT @batch AS successful_batch_id;
END TRY
BEGIN CATCH
 -- Restore the previous Silver snapshot and log the failure.
 IF @@TRANCOUNT>0 ROLLBACK TRANSACTION;
 INSERT silver.eb_fl579_transformation_log(batch_id,source_name,source_table,target_table,started_at,finished_at,status,message)
 VALUES(@batch,N'Flash Eurobarometer 579',N'bronze.eb_fl579_youths / parents',N'silver.eb_fl579_youths / parents',@started,SYSUTCDATETIME(),'FAILED',ERROR_MESSAGE());
 THROW;
END CATCH;
