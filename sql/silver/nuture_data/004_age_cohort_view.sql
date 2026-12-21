USE [main-db];
GO
-- The independent experiment has no documented participant ages.
CREATE OR ALTER VIEW silver.v_nature_mendeley_age_18 AS
SELECT s.*, s.social_media_hours AS usage_hours,
       -- Assumed from sample sizes (code 2 majority = Male); not source-verified.
       CASE s.gender_code WHEN 1 THEN N'female' WHEN 2 THEN N'male'
            ELSE N'unknown' END AS gender_group,
       CASE WHEN s.crt_reflective_score BETWEEN 0 AND 1 THEN N'low'
            WHEN s.crt_reflective_score = 2 THEN N'medium'
            WHEN s.crt_reflective_score = 3 THEN N'high' END AS crt_performance_group,
       s.social_media_hours AS usage_original_value,
       N'hours' AS usage_original_unit,
       N'Social media (daily hours)' AS usage_source_question,
       N'identity: source hours' AS usage_conversion_rule
FROM silver.nature_mendeley_survey AS s WHERE s.age_years = 18;
GO

-- The interruption source has no documented age, country or media-use duration.
CREATE OR ALTER VIEW silver.v_nature_interruption_join_fields AS
SELECT s.folder_id AS source_participant_id,
       CAST(NULL AS INT) AS age_years,
       CAST(NULL AS NVARCHAR(2)) AS country,
       CAST(NULL AS DECIMAL(10,4)) AS usage_hours
FROM silver.nature_participant_questionnaire AS s;
GO
