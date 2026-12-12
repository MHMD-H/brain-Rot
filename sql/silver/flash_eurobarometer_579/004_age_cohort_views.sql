USE [main-db];
GO
-- The CSV Bronze load carries Stata value labels; accept only the documented
-- sd2 codes or their exact labels. Parent d1 is the parent's age, not this age.
CREATE OR ALTER VIEW silver.v_eb_youth_16_18 AS
SELECT s.*, s.iso_country_code AS country,
       CASE WHEN LTRIM(RTRIM(s.response_sd1)) IN (N'1',N'A boy') THEN N'male'
         WHEN LTRIM(RTRIM(s.response_sd1)) IN (N'2',N'A girl') THEN N'female'
         WHEN LTRIM(RTRIM(s.response_sd1)) = N'3'
           OR LTRIM(RTRIM(s.response_sd1)) LIKE N'None of the above%'
           THEN N'other_or_undisclosed'
         ELSE N'unknown' END AS gender_group,
       CASE WHEN s.response_q3_1_hr BETWEEN 0 AND 24
                 AND s.response_q3_1_min BETWEEN 0 AND 60
                 AND s.response_q3_1_hr*60+s.response_q3_1_min <= 1440
            THEN CAST(s.response_q3_1_hr + s.response_q3_1_min/60.0 AS DECIMAL(10,4)) END AS youth_study_hours_school_day,
       CASE WHEN s.response_q3_3_hr BETWEEN 0 AND 24
                 AND s.response_q3_3_min BETWEEN 0 AND 60
                 AND s.response_q3_3_hr*60+s.response_q3_3_min <= 1440
            THEN CAST(s.response_q3_3_hr + s.response_q3_3_min/60.0 AS DECIMAL(10,4)) END AS youth_messaging_hours_school_day,
       CASE WHEN s.response_q3_4_hr BETWEEN 0 AND 24
                 AND s.response_q3_4_min BETWEEN 0 AND 60
                 AND s.response_q3_4_hr*60+s.response_q3_4_min <= 1440
            THEN CAST(s.response_q3_4_hr + s.response_q3_4_min/60.0 AS DECIMAL(10,4)) END AS youth_video_hours_school_day,
       CASE WHEN s.response_q3_5_hr BETWEEN 0 AND 24
                 AND s.response_q3_5_min BETWEEN 0 AND 60
                 AND s.response_q3_5_hr*60+s.response_q3_5_min <= 1440
            THEN CAST(s.response_q3_5_hr + s.response_q3_5_min/60.0 AS DECIMAL(10,4)) END AS youth_gaming_hours_school_day,
       CASE WHEN s.response_q2_1_hr BETWEEN 0 AND 24
                 AND s.response_q2_1_min BETWEEN 0 AND 60
                 AND s.response_q2_1_hr*60+s.response_q2_1_min <= 1440
            THEN CAST(s.response_q2_1_hr + s.response_q2_1_min/60.0 AS DECIMAL(10,4)) END AS youth_total_screen_hours_school_day,
       CASE WHEN s.response_q2_2_hr BETWEEN 0 AND 24
                 AND s.response_q2_2_min BETWEEN 0 AND 60
                 AND s.response_q2_2_hr*60+s.response_q2_2_min <= 1440
            THEN CAST(s.response_q2_2_hr + s.response_q2_2_min/60.0 AS DECIMAL(10,4)) END AS youth_total_screen_hours_weekend,
       (CASE WHEN s.response_q2_2_hr BETWEEN 0 AND 24
                 AND s.response_q2_2_min BETWEEN 0 AND 60
                 AND s.response_q2_2_hr*60+s.response_q2_2_min <= 1440
            THEN CAST(s.response_q2_2_hr + s.response_q2_2_min/60.0 AS DECIMAL(10,4)) END) - (CASE WHEN s.response_q2_1_hr BETWEEN 0 AND 24
                 AND s.response_q2_1_min BETWEEN 0 AND 60
                 AND s.response_q2_1_hr*60+s.response_q2_1_min <= 1440
            THEN CAST(s.response_q2_1_hr + s.response_q2_1_min/60.0 AS DECIMAL(10,4)) END)
         AS youth_screen_weekend_minus_schoolday_hours,
       s.response_q3_2_hr AS usage_original_hours,
       s.response_q3_2_min AS usage_original_minutes,
       N'hours and minutes' AS usage_original_unit,
       N'Q3: typical weekday using social media (q3_2_hr + q3_2_min)' AS usage_source_question,
       N'hours + minutes / 60; valid total <= 24 hours' AS usage_conversion_rule,
       CASE WHEN s.response_q3_2_hr BETWEEN 0 AND 24
                 AND s.response_q3_2_min BETWEEN 0 AND 60
                 AND s.response_q3_2_hr * 60 + s.response_q3_2_min <= 1440
            THEN CAST(s.response_q3_2_hr + s.response_q3_2_min / 60.0 AS DECIMAL(10,4)) END AS usage_hours,
       CASE LTRIM(RTRIM(s.response_sd2))
    WHEN N'4' THEN 16 WHEN N'16 years old' THEN 16
    WHEN N'5' THEN 17 WHEN N'17 years old' THEN 17
    WHEN N'6' THEN 18 WHEN N'18 years old' THEN 18 END AS age_years
FROM silver.eb_fl579_youths AS s
WHERE LTRIM(RTRIM(s.response_sd2)) IN (N'4',N'5',N'6',N'16 years old',N'17 years old',N'18 years old');
GO
CREATE OR ALTER VIEW silver.v_eb_parent_reported_child_16_18 AS
SELECT s.*, s.iso_country_code AS country,
       -- SD1 describes the child, not the parent respondent.
       CASE WHEN LTRIM(RTRIM(s.response_sd1)) IN (N'1',N'A boy') THEN N'male'
         WHEN LTRIM(RTRIM(s.response_sd1)) IN (N'2',N'A girl') THEN N'female'
         WHEN LTRIM(RTRIM(s.response_sd1)) = N'3'
           OR LTRIM(RTRIM(s.response_sd1)) LIKE N'None of the above%'
           THEN N'other_or_undisclosed'
         ELSE N'unknown' END AS gender_group,
       s.response_q2_1_hr AS screen_original_hours,
       s.response_q2_1_min AS screen_original_minutes,
       N'hours and minutes' AS screen_original_unit,
       N'Q2a: estimated child school-day total screen time; component linkage unverified' AS screen_source_question,
       N'hours + minutes / 60; valid total <= 24 hours' AS screen_conversion_rule,
       CASE WHEN s.response_q2_1_hr BETWEEN 0 AND 24
                 AND s.response_q2_1_min BETWEEN 0 AND 60
                 AND s.response_q2_1_hr * 60 + s.response_q2_1_min <= 1440
            THEN CAST(s.response_q2_1_hr + s.response_q2_1_min / 60.0 AS DECIMAL(10,4)) END AS screen_hours,
       CAST(NULL AS DECIMAL(10,4)) AS usage_hours,
       CASE LTRIM(RTRIM(s.response_sd2))
    WHEN N'4' THEN 16 WHEN N'16 years old' THEN 16
    WHEN N'5' THEN 17 WHEN N'17 years old' THEN 17
    WHEN N'6' THEN 18 WHEN N'18 years old' THEN 18 END AS age_years
FROM silver.eb_fl579_parents AS s
WHERE LTRIM(RTRIM(s.response_sd2)) IN (N'4',N'5',N'6',N'16 years old',N'17 years old',N'18 years old');
GO
