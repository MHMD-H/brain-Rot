USE [main-db];
GO
CREATE OR ALTER VIEW gold.v_ukhls_16_18 AS
SELECT N'UKHLS_wave15' AS source_id, m.pidp AS source_person_id,
       m.wave_number, m.age AS age_years, s.country, s.gender_group, s.usage_hours,
       m.loneliness_score,
       N'o_sclonely' AS loneliness_source_column,
       N'Loneliness frequency; full questionnaire item wording unverified' AS loneliness_question_display,
       m.loneliness_label, m.isolation_score, m.isolation_label,
       m.ghq_caseness_score, m.sf12_mental, m.life_sat_mean,
       m.sex_key, m.region_key, m.loneliness_key,
       m.net_use_code, CAST(NULL AS DECIMAL(10,4)) AS social_media_hours,
       N'Social-media hours are not present in the loaded Wave 15 file' AS social_media_hours_null_reason,
       m.weight_individual_lw, m.weight_self_completion_lw
FROM gold.loneliness_trends_mart AS m
JOIN silver.v_ukhls_16_18 AS s ON s.pidp=m.pidp AND s.wave_number=m.wave_number;
GO
