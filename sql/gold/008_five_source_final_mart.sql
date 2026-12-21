USE [main-db];
GO

-- Run after Silver cohort views 004, FL579 Gold 004, UKHLS Gold 005,
-- and Nature Gold 004. Grain: one youth response x matched CRT tier x
-- interruption task (or one youth row when no CRT/RT match exists).
-- Other sources are group summaries of independent people, not person joins.
CREATE OR ALTER VIEW gold.v_five_source_final_mart AS
WITH parent_base AS (
    SELECT age_years, country, gender_group, fact_id, screen_hours,
           child_perceived_impact_ordinal,
           CASE WHEN child_social_media_use_source_answer IN
                     (N'1',N'2',N'Yes, regularly',N'Yes, occasionally') THEN 1
                WHEN child_social_media_use_source_answer IN (N'3',N'No') THEN 0
           END AS child_uses_social_media
    FROM gold.v_eb_parent_reported_child_16_18
),
parent_group AS (
    SELECT age_years, country, gender_group, child_uses_social_media,
           COUNT_BIG(*) AS parent_response_count,
           AVG(screen_hours) AS parent_avg_total_screen_hours,
           AVG(CAST(child_perceived_impact_ordinal AS DECIMAL(10,4)))
             AS parent_avg_perceived_impact_ordinal
    FROM parent_base
    WHERE child_uses_social_media IS NOT NULL
    GROUP BY age_years, country, gender_group, child_uses_social_media
),
ukhls_group AS (
    SELECT age_years, gender_group, COUNT_BIG(*) AS ukhls_response_count,
           AVG(CAST(loneliness_score AS DECIMAL(10,4))) AS ukhls_avg_loneliness_score,
           AVG(CAST(ghq_caseness_score AS DECIMAL(10,4))) AS ukhls_avg_ghq_caseness_score
    FROM gold.v_ukhls_16_18
    GROUP BY age_years, gender_group
),
-- Mendeley is an independent age-18 cohort. Gender mapping is assumed in
-- Nature Silver (source code 1=female, 2=male), pending codebook validation.
-- Requiring a common age, gender and one-hour social-use band can reduce
-- coverage; this is not an individual-level match or missing-value imputation.
mendeley_group AS (
    SELECT age_years, gender_group,
           CAST(FLOOR(usage_hours) AS INT) AS social_hours_band_start,
           crt_performance_group, COUNT_BIG(*) AS mendeley_response_count,
           AVG(CAST(cognitive_reflection_crt_score AS DECIMAL(10,4)))
             AS mendeley_avg_crt_score,
           AVG(CAST(working_memory_rspan_score AS DECIMAL(10,4)))
             AS mendeley_avg_rspan_score
    FROM gold.v_nature_mendeley_memory_task_mart
    WHERE usage_hours BETWEEN 0 AND 24 AND crt_performance_group IS NOT NULL
      AND gender_group IN (N'male',N'female')
    GROUP BY age_years, gender_group,
             CAST(FLOOR(usage_hours) AS INT), crt_performance_group
),
interruption_group AS (
    SELECT task_code, rt_performance_group,
           COUNT_BIG(*) AS interruption_paired_task_count,
           COUNT(DISTINCT source_participant_id) AS interruption_participant_count,
           AVG(post_mean_rt_seconds) AS interruption_avg_post_rt_seconds,
           AVG(accuracy_delta) AS interruption_avg_accuracy_delta,
           MIN(rt_one_third_seconds) AS rt_first_tertile_seconds,
           MAX(rt_two_thirds_seconds) AS rt_second_tertile_seconds
    FROM gold.v_nature_interruption_rt_bands
    GROUP BY task_code, rt_performance_group
)
SELECT ROW_NUMBER() OVER
         (ORDER BY y.fact_id, COALESCE(m.crt_performance_group,N''),
                   COALESCE(i.task_code,N'')) AS final_mart_id,
       y.fact_id AS fl579_youth_mart_id,
       y.source_person_id AS fl579_youth_respondent_id,
       y.age_years, y.country, y.gender_group,
       y.usage_hours AS youth_social_media_hours,
       CAST(FLOOR(y.usage_hours) AS INT) AS social_hours_band_start,
       y.perceived_impact_ordinal AS youth_perceived_impact_ordinal,
       y.perceived_social_time_code AS youth_perceived_social_time_code,
       y.primary_social_reason_code AS youth_primary_social_reason_code,
       y.youth_q6b_1_selected AS youth_q6b_1_selected,
       y.youth_q6b_2_selected AS youth_q6b_2_selected,
       y.youth_q6b_3_selected AS youth_q6b_3_selected,
       y.youth_q6b_4_selected AS youth_q6b_4_selected,
       y.youth_q6b_5_selected AS youth_q6b_5_selected,
       y.youth_q6b_6_selected AS youth_q6b_6_selected,
       y.youth_q6b_7_selected AS youth_q6b_7_selected,
       y.youth_q6b_8_selected AS youth_q6b_8_selected,
       y.youth_q6b_9_selected AS youth_q6b_9_selected,
       y.youth_q6b_10_selected AS youth_q6b_10_selected,
       y.youth_q10_1_selected AS youth_q10_1_selected,
       y.youth_q10_2_selected AS youth_q10_2_selected,
       y.youth_q10_3_selected AS youth_q10_3_selected,
       y.youth_q10_4_selected AS youth_q10_4_selected,
       y.youth_q10_5_selected AS youth_q10_5_selected,
       y.youth_q10_6_selected AS youth_q10_6_selected,
       y.youth_q10_7_selected AS youth_q10_7_selected,
       y.youth_q10_8_selected AS youth_q10_8_selected,
       y.youth_q10_9_selected AS youth_q10_9_selected,
       y.youth_q10_10_selected AS youth_q10_10_selected,
       y.youth_q10_11_selected AS youth_q10_11_selected,
       y.youth_q10_12_selected AS youth_q10_12_selected,
       y.youth_q10_13_selected AS youth_q10_13_selected,
       p.parent_response_count, p.parent_avg_total_screen_hours,
       p.parent_avg_perceived_impact_ordinal,
       u.ukhls_response_count, u.ukhls_avg_loneliness_score,
       u.ukhls_avg_ghq_caseness_score,
       m.crt_performance_group, m.mendeley_response_count,
       m.mendeley_avg_crt_score, m.mendeley_avg_rspan_score,
       i.task_code AS interruption_task_code,
       i.interruption_paired_task_count, i.interruption_participant_count,
       i.interruption_avg_post_rt_seconds, i.interruption_avg_accuracy_delta,
       i.rt_first_tertile_seconds, i.rt_second_tertile_seconds,
       CASE WHEN p.parent_response_count IS NOT NULL THEN 1 ELSE 0 END AS parent_matched,
       CASE WHEN u.ukhls_response_count IS NOT NULL THEN 1 ELSE 0 END AS ukhls_matched,
       CASE WHEN m.mendeley_response_count IS NOT NULL THEN 1 ELSE 0 END AS mendeley_matched,
       CASE WHEN i.interruption_paired_task_count IS NOT NULL THEN 1 ELSE 0 END
         AS interruption_matched,
       -- V2 appends seven columns after the historical 55-column V1 prefix.
       y.youth_study_hours_school_day,
       y.youth_messaging_hours_school_day,
       y.youth_video_hours_school_day,
       y.youth_gaming_hours_school_day,
       y.youth_total_screen_hours_school_day,
       y.youth_total_screen_hours_weekend,
       y.youth_screen_weekend_minus_schoolday_hours
FROM gold.v_eb_youth_16_18 AS y
LEFT JOIN parent_group AS p
  ON p.age_years=y.age_years AND p.country=y.country
 AND p.gender_group=y.gender_group
 AND y.gender_group IN (N'male',N'female')
 AND p.child_uses_social_media=CASE WHEN y.usage_hours>0 THEN 1 ELSE 0 END
LEFT JOIN ukhls_group AS u
  ON u.age_years=y.age_years AND u.gender_group=y.gender_group
 AND y.gender_group IN (N'male',N'female')
LEFT JOIN mendeley_group AS m
  ON m.age_years=y.age_years
 AND m.gender_group=y.gender_group
 AND y.gender_group IN (N'male',N'female')
 AND m.social_hours_band_start=CAST(FLOOR(y.usage_hours) AS INT)
LEFT JOIN interruption_group AS i
  ON i.rt_performance_group=m.crt_performance_group
WHERE y.usage_hours BETWEEN 0 AND 24;
GO

-- Check group coverage and generated row IDs after upstream views are loaded.
SELECT COUNT_BIG(*) AS final_rows,
       COUNT_BIG(DISTINCT final_mart_id) AS distinct_final_ids,
       COUNT_BIG(DISTINCT fl579_youth_mart_id) AS represented_youth,
       SUM(CAST(parent_matched AS BIGINT)) AS rows_with_parent_group,
       SUM(CAST(ukhls_matched AS BIGINT)) AS rows_with_ukhls_group,
       SUM(CAST(mendeley_matched AS BIGINT)) AS rows_with_mendeley_group,
       SUM(CAST(interruption_matched AS BIGINT)) AS rows_with_interruption_group
FROM gold.v_five_source_final_mart;
GO

-- Youth-level match coverage (the view can contain several scenario rows per
-- youth, so counting matched rows alone inflates the apparent coverage).
SELECT age_years, gender_group,
       COUNT_BIG(DISTINCT fl579_youth_mart_id) AS youth_count,
       COUNT_BIG(DISTINCT CASE WHEN mendeley_matched=1
                              THEN fl579_youth_mart_id END) AS youth_with_mendeley,
       COUNT_BIG(DISTINCT CASE WHEN mendeley_matched=0
                              THEN fl579_youth_mart_id END) AS youth_without_mendeley
FROM gold.v_five_source_final_mart
GROUP BY age_years, gender_group
ORDER BY age_years, gender_group;
GO
