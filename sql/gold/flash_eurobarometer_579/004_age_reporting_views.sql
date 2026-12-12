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
       N'Q2a. How much time on average do you think you spend on screens (smartphone, computer, tablet, TV, gaming console included) in total ...? On a typical school day' AS school_day_screen_question_text,
       N'q2_1_hr + q2_1_min; derived from the school-day item label' AS school_day_screen_source_columns,
       N'Youth Volume B Q2a B6 heading + q2_1_hr/min school-day labels + q2_1_r; routing not fully verified' AS school_day_screen_mapping_status,
       CASE WHEN s.response_q2_1_hr BETWEEN 0 AND 24 AND s.response_q2_1_min BETWEEN 0 AND 60
                 AND s.response_q2_1_hr*60+s.response_q2_1_min <= 1440
            THEN CAST(s.response_q2_1_hr * 60 + s.response_q2_1_min AS DECIMAL(8,1)) END AS school_day_screen_minutes,
       N'q3_2_hr + q3_2_min' AS social_media_duration_source_columns,
       N'Q3. On a typical day (from Monday to Friday), how much time on average do you think you spend on screens, for each of the following? Using social media' AS social_media_duration_question_display,
       N'ZA9166 youth English questionnaire Q3 + q3_2_hr/min item labels + q3_2_r category label' AS social_media_duration_mapping_evidence,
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
       N'q4_2' AS perceived_social_time_source_column,
       N'Q4. And, overall, would you say the amount of time you spend on social media per day is too much, about the right amount, too little, or unknown?' AS perceived_social_time_question_display,
       s.response_q4_2 AS perceived_social_time_source_answer,
       CASE LTRIM(RTRIM(s.response_q4_2))
            WHEN N'1' THEN 1 WHEN N'Too much' THEN 1
            WHEN N'2' THEN 2 WHEN N'About the right amount' THEN 2
            WHEN N'3' THEN 3 WHEN N'Too little' THEN 3 END AS perceived_social_time_code,
       N'Q6a. What are the main reasons why you use social media? Firstly?' AS reason_question_display,
       N'q6a' AS reason_source_column,
       s.response_q6a AS reason_source_answer,
       CASE LTRIM(RTRIM(s.response_q6a))
            WHEN N'1' THEN 1 WHEN N'Staying in contact with friends or family' THEN 1
            WHEN N'2' THEN 2 WHEN N'Entertainment' THEN 2
            WHEN N'3' THEN 3 WHEN N'Following the content of influencers or creators' THEN 3
            WHEN N'4' THEN 4 WHEN N'Following news or gathering information' THEN 4
            WHEN N'5' THEN 5 WHEN N'Expressing myself or sharing content' THEN 5
            WHEN N'6' THEN 6 WHEN N'Participating in online group discussions' THEN 6
            WHEN N'7' THEN 7 WHEN N'Getting likes, comments or followers' THEN 7
            WHEN N'8' THEN 8 WHEN N'Meeting new people' THEN 8
            WHEN N'9' THEN 9 WHEN N'I have nothing else to do' THEN 9 END AS primary_social_reason_code,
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
            ELSE s.response_q6a END AS reason_answer_label,
       -- Q6b additional reasons and Q10 seen/experienced items: binary multi-select.
       -- Unknown codes remain NULL; item wording is catalogued separately.
       CASE LTRIM(RTRIM(s.response_q6b_1))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q6b_1_selected,
       CASE LTRIM(RTRIM(s.response_q6b_2))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q6b_2_selected,
       CASE LTRIM(RTRIM(s.response_q6b_3))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q6b_3_selected,
       CASE LTRIM(RTRIM(s.response_q6b_4))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q6b_4_selected,
       CASE LTRIM(RTRIM(s.response_q6b_5))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q6b_5_selected,
       CASE LTRIM(RTRIM(s.response_q6b_6))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q6b_6_selected,
       CASE LTRIM(RTRIM(s.response_q6b_7))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q6b_7_selected,
       CASE LTRIM(RTRIM(s.response_q6b_8))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q6b_8_selected,
       CASE LTRIM(RTRIM(s.response_q6b_9))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q6b_9_selected,
       CASE LTRIM(RTRIM(s.response_q6b_10))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q6b_10_selected,
       CASE LTRIM(RTRIM(s.response_q10_1))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q10_1_selected,
       CASE LTRIM(RTRIM(s.response_q10_2))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q10_2_selected,
       CASE LTRIM(RTRIM(s.response_q10_3))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q10_3_selected,
       CASE LTRIM(RTRIM(s.response_q10_4))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q10_4_selected,
       CASE LTRIM(RTRIM(s.response_q10_5))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q10_5_selected,
       CASE LTRIM(RTRIM(s.response_q10_6))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q10_6_selected,
       CASE LTRIM(RTRIM(s.response_q10_7))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q10_7_selected,
       CASE LTRIM(RTRIM(s.response_q10_8))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q10_8_selected,
       CASE LTRIM(RTRIM(s.response_q10_9))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q10_9_selected,
       CASE LTRIM(RTRIM(s.response_q10_10))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q10_10_selected,
       CASE LTRIM(RTRIM(s.response_q10_11))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q10_11_selected,
       CASE LTRIM(RTRIM(s.response_q10_12))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q10_12_selected,
       CASE LTRIM(RTRIM(s.response_q10_13))
            WHEN N'1' THEN 1 WHEN N'Selected' THEN 1
            WHEN N'0' THEN 0 WHEN N'Not Selected' THEN 0 END AS youth_q10_13_selected,
       -- V2 expansion: named, deterministic Silver measures; original grain unchanged.
       s.youth_study_hours_school_day,
       s.youth_messaging_hours_school_day,
       s.youth_video_hours_school_day,
       s.youth_gaming_hours_school_day,
       s.youth_total_screen_hours_school_day,
       s.youth_total_screen_hours_weekend,
       s.youth_screen_weekend_minus_schoolday_hours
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
