USE [main-db];
GO
-- Youth business question: association of source-reported social-media duration
-- and perceived impact among ages 16-18. Grain: one independent youth response.
-- participant_id is the source business key; fact_id and participant_key are
-- Gold surrogate keys. Q7 is perception, not a clinical diagnosis.
CREATE OR ALTER VIEW gold.v_eb_youth_16_18 AS
SELECT f.fact_id, f.participant_key, N'FL579_youth_v1.0.0' AS source_id,
       f.participant_id AS source_person_id, s.age_years, s.country, s.gender_group, s.usage_hours,
       s.usage_original_hours, s.usage_original_minutes,
       s.usage_original_unit, s.usage_source_question, s.usage_conversion_rule,
       d.iso_country_code, d.country_label, d.interview_language,
       f.weight_w1, f.weight_w87,
       s.response_sd2 AS sd2_source_response,
       N'sd2' AS age_source_column,
       N'SD2. How old are you?' AS age_question_display,
       CONCAT(s.age_years, N' years old') AS age_answer_label,
       N'Q2a school-day total screen time; complete wording unverified' AS school_day_screen_question_text,
       N'q2_1_hr + q2_1_min; derived from the school-day item label' AS school_day_screen_source_columns,
       N'Q2a total-screen construct verified; exact component wording unverified' AS school_day_screen_mapping_status,
       CASE WHEN s.response_q2_1_hr BETWEEN 0 AND 24 AND s.response_q2_1_min BETWEEN 0 AND 60
                 AND s.response_q2_1_hr*60+s.response_q2_1_min <= 1440
            THEN CAST(s.response_q2_1_hr * 60 + s.response_q2_1_min AS DECIMAL(8,1)) END AS school_day_screen_minutes,
       N'q3_2_hr + q3_2_min' AS social_media_duration_source_columns,
       N'Q3b. On a typical day (from Monday to Friday), how much time on average do you think you spend on screens, for each of the following? Using social media' AS social_media_duration_question_display,
       N'Q3b Volume B heading + q3_2_hr/min item labels + q3_2_r category label' AS social_media_duration_mapping_evidence,
       N'FL579 youth ZA9166 v1.0.0' AS social_media_duration_definition_version,
       CASE WHEN s.response_q3_2_hr BETWEEN 0 AND 24 AND s.response_q3_2_min BETWEEN 0 AND 60
                 AND s.response_q3_2_hr*60+s.response_q3_2_min <= 1440
            THEN CAST(s.response_q3_2_hr*60+s.response_q3_2_min AS DECIMAL(8,1)) END AS social_media_minutes_school_day,
       s.response_q3_2_r AS social_media_duration_band_source_answer,
       N'q7' AS perceived_impact_source_column,
       N'Q7. Overall, would you say social media have a positive or negative impact on your mental wellbeing (for example your mood, stress levels or how you feel about yourself)?' AS perceived_impact_question_text,
       s.response_q7 AS perceived_impact_source_answer,
       CASE LTRIM(RTRIM(s.response_q7))
            WHEN N'1' THEN N'Very positive' WHEN N'2' THEN N'Rather positive'
            WHEN N'3' THEN N'Neither positive nor negative'
            WHEN N'4' THEN N'Rather negative' WHEN N'5' THEN N'Very negative'
            WHEN N'6' THEN N'Don''t know' WHEN N'.a' THEN N'Inapplicable'
            ELSE s.response_q7 END AS perceived_impact_answer_label,
       CASE WHEN LTRIM(RTRIM(s.response_q7)) IN (N'1',N'Very positive') THEN 1
            WHEN LTRIM(RTRIM(s.response_q7)) IN (N'2',N'Rather positive') THEN 2
            WHEN LTRIM(RTRIM(s.response_q7)) IN (N'3',N'Neither positive nor negative') THEN 3
            WHEN LTRIM(RTRIM(s.response_q7)) IN (N'4',N'Rather negative') THEN 4
            WHEN LTRIM(RTRIM(s.response_q7)) IN (N'5',N'Very negative') THEN 5 END AS perceived_impact_ordinal,
       N'Q6a. What are the main reasons why you use social media? Firstly' AS reason_question_display,
       N'q6a' AS reason_source_column,
       s.response_q6a AS reason_source_answer,
       CASE LTRIM(RTRIM(s.response_q6a))
            WHEN N'1' THEN N'Staying in contact with friends or family'
            WHEN N'2' THEN N'Entertainment'
            WHEN N'3' THEN N'Following the content of influencers or creators'
            WHEN N'4' THEN N'Following news or gathering information'
            WHEN N'5' THEN N'Expressing myself or sharing content'
            WHEN N'6' THEN N'Participating in online group discussions'
            WHEN N'7' THEN N'Getting likes, comments or followers'
            WHEN N'8' THEN N'Meeting new people'
            WHEN N'9' THEN N'I have nothing else to do'
            WHEN N'10' THEN N'Don''t know'
            WHEN N'.a' THEN N'Inapplicable'
            ELSE s.response_q6a END AS reason_answer_label
FROM gold.fact_eb_youths_survey AS f
JOIN gold.dim_eb_youths_participants AS d ON d.participant_key=f.participant_key
JOIN silver.v_eb_youth_16_18 AS s ON s.participant_id=f.participant_id;
GO
CREATE OR ALTER VIEW gold.v_eb_parent_reported_child_16_18 AS
-- Parent business question: reported child use, views and actions. Grain: one
-- independent parent response; item-specific Q8/Q10 meanings unverified.
SELECT f.fact_id, f.participant_key, N'FL579_parent_v1.0.0' AS source_id,
       f.participant_id AS source_person_id, s.age_years AS reported_child_age_years,
       s.age_years, s.country, s.gender_group, s.usage_hours, s.screen_hours,
       s.screen_original_hours, s.screen_original_minutes,
       s.screen_original_unit, s.screen_source_question, s.screen_conversion_rule,
       d.iso_country_code, d.country_label, d.interview_language,
       f.weight_w1, f.weight_w87,
       s.response_sd2 AS sd2_source_response, N'sd2' AS age_source_column,
       N'SD2. How old is your child?' AS age_question_text,
       CONCAT(s.age_years, N' years old') AS age_answer_label,
       s.response_d1 AS parent_age_response,
       N'Q2a estimated child school-day total screen time; complete wording and component linkage unverified' AS school_day_screen_question_text,
       N'q2_1_hr + q2_1_min; parent estimate for reported child' AS school_day_screen_source_columns,
       N'unverified column-to-Q2a linkage; confirm with source codebook' AS school_day_screen_mapping_status,
       CASE WHEN s.response_q2_1_hr BETWEEN 0 AND 24 AND s.response_q2_1_min BETWEEN 0 AND 60
                 AND s.response_q2_1_hr*60+s.response_q2_1_min <= 1440
            THEN CAST(s.response_q2_1_hr * 60 + s.response_q2_1_min AS DECIMAL(8,1)) END AS school_day_screen_minutes,
       N'dx1' AS child_social_media_use_source_column,
       N'DX1. To the best of your knowledge, does your child use social media?' AS child_social_media_use_question_text,
       s.response_dx1 AS child_social_media_use_source_answer,
       CASE LTRIM(RTRIM(s.response_dx1))
            WHEN N'1' THEN N'Yes, regularly' WHEN N'2' THEN N'Yes, occasionally'
            WHEN N'3' THEN N'No' WHEN N'4' THEN N'Don''t know'
            ELSE s.response_dx1 END AS child_social_media_use_answer_label,
       N'q6' AS child_perceived_impact_source_column,
       N'Q6. Overall, would you say social media have a positive or negative impact on your child''s mental wellbeing (for example their mood, stress levels or self-esteem)?' AS child_perceived_impact_question_text,
       s.response_q6 AS child_perceived_impact_source_answer,
       CASE LTRIM(RTRIM(s.response_q6))
            WHEN N'1' THEN N'Very positive' WHEN N'2' THEN N'Rather positive'
            WHEN N'3' THEN N'Neither positive nor negative'
            WHEN N'4' THEN N'Rather negative' WHEN N'5' THEN N'Very negative'
            WHEN N'6' THEN N'Don''t know' WHEN N'9' THEN N'Inapplicable'
            ELSE s.response_q6 END AS child_perceived_impact_answer_label,
       CASE WHEN LTRIM(RTRIM(s.response_q6)) IN (N'1',N'Very positive') THEN 1
            WHEN LTRIM(RTRIM(s.response_q6)) IN (N'2',N'Rather positive') THEN 2
            WHEN LTRIM(RTRIM(s.response_q6)) IN (N'3',N'Neither positive nor negative') THEN 3
            WHEN LTRIM(RTRIM(s.response_q6)) IN (N'4',N'Rather negative') THEN 4
            WHEN LTRIM(RTRIM(s.response_q6)) IN (N'5',N'Very negative') THEN 5 END AS child_perceived_impact_ordinal,
       N'q8_1' AS q8_item_source_column,
       N'Q8 battery item wording unverified' AS q8_item_question_text,
       s.response_q8_1 AS q8_item_source_answer,
       CASE LTRIM(RTRIM(s.response_q8_1))
            WHEN N'1' THEN N'Totally agree' WHEN N'2' THEN N'Tend to agree'
            WHEN N'3' THEN N'Tend to disagree' WHEN N'4' THEN N'Totally disagree'
            WHEN N'5' THEN N'DK' WHEN N'9' THEN N'Inapplicable'
            ELSE s.response_q8_1 END AS q8_item_answer_label,
       N'q10_1' AS q10_item_source_column,
       N'Q10 action item wording unverified' AS q10_item_question_text,
       s.response_q10_1 AS q10_item_source_answer,
       CASE LTRIM(RTRIM(s.response_q10_1))
            WHEN N'0' THEN N'Not selected' WHEN N'1' THEN N'Selected'
            WHEN N'9' THEN N'Inapplicable' ELSE s.response_q10_1
            END AS q10_item_answer_label
FROM gold.fact_eb_parents_survey AS f
JOIN gold.dim_eb_parents_participants AS d ON d.participant_key=f.participant_key
JOIN silver.v_eb_parent_reported_child_16_18 AS s ON s.participant_id=f.participant_id;
GO
