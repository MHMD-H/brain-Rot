USE [main-db];
GO
CREATE OR ALTER VIEW gold.v_nature_mendeley_age_18 AS
SELECT N'Mendeley_survey' AS source_id, f.participant_id AS source_person_id,
       d.age_years, f.social_media_hours, f.mmi_score, f.dass_score,
       f.crt_reflective_score, f.rspan_score
FROM gold.fact_nature_mendeley_cognition AS f
JOIN gold.dim_nature_mendeley_respondent AS d ON d.respondent_sk=f.respondent_sk
JOIN silver.v_nature_mendeley_age_18 AS s ON s.participant_id=f.participant_id;
GO
-- Supporting mart: daily social-media hours and cognitive measures at age 18.
-- Grain: one validated Mendeley response; no link to the experiment.
CREATE OR ALTER VIEW gold.v_nature_mendeley_memory_task_mart AS
SELECT N'Mendeley_survey' AS source_id,
       f.participant_id AS source_person_id, f.mendeley_fact_id,
       d.respondent_sk, d.age_years, d.gender_label, s.gender_group,
       s.crt_performance_group, d.mmi_tier,
       f.social_media_hours, s.usage_hours,
       s.usage_original_value, s.usage_original_unit,
       s.usage_source_question, s.usage_conversion_rule,
       f.rspan_score AS working_memory_rspan_score,
       f.crt_reflective_score AS cognitive_reflection_crt_score,
       f.n_tlx_av_score AS perceived_task_workload_score,
       f.motivation_score AS task_motivation_score,
       f.mmi_score AS media_multitasking_score
FROM gold.fact_nature_mendeley_cognition AS f
JOIN gold.dim_nature_mendeley_respondent AS d
  ON d.respondent_sk=f.respondent_sk
JOIN silver.v_nature_mendeley_age_18 AS s ON s.participant_id=f.participant_id
WHERE d.age_years=18;
GO
-- Existing fact already has folder_id x task x phase grain and FK constraints.
CREATE OR ALTER VIEW gold.v_nature_experiment_pre_post AS
SELECT N'Independent_interruption_experiment' AS source_id,
       f.folder_id AS source_participant_id, f.participant_sk, f.task_phase_sk,
       p.interrupt_group, t.task_code, t.measure_phase,
       N'acc.csv / folder_id + task + phase' AS accuracy_source_definition,
       f.accuracy, N'proportion' AS accuracy_unit,
       N'rt.csv / folder_id + task + phase; responded trials only' AS rt_source_definition,
       f.mean_rt_seconds, N'seconds' AS rt_unit,
       f.total_trials_count, f.responded_trials_count, f.timeout_trials_count,
       CAST(NULL AS INT) AS age_years
FROM gold.fact_nature_task_performance AS f
JOIN gold.dim_nature_participant AS p ON p.participant_sk=f.participant_sk
JOIN gold.dim_nature_task_phase AS t ON t.task_phase_sk=f.task_phase_sk
WHERE t.measure_phase IN ('pre','post');
GO
-- Pair the same participant and task before comparing phases; one row per
-- folder_id x task, without treating trials or phases as independent people.
CREATE OR ALTER VIEW gold.v_nature_interruption_paired AS
SELECT e.source_id, e.source_participant_id, e.interrupt_group, e.task_code,
       MAX(s.usage_hours) AS usage_hours,
       MAX(CASE WHEN measure_phase='pre' THEN accuracy END) AS pre_accuracy,
       MAX(CASE WHEN measure_phase='post' THEN accuracy END) AS post_accuracy,
       MAX(CASE WHEN measure_phase='pre' THEN mean_rt_seconds END) AS pre_mean_rt_seconds,
       MAX(CASE WHEN measure_phase='post' THEN mean_rt_seconds END) AS post_mean_rt_seconds,
       MAX(CASE WHEN measure_phase='pre' THEN total_trials_count END) AS pre_trials,
       MAX(CASE WHEN measure_phase='post' THEN total_trials_count END) AS post_trials,
       MAX(CASE WHEN measure_phase='pre' THEN responded_trials_count END) AS pre_responded_trials,
       MAX(CASE WHEN measure_phase='post' THEN responded_trials_count END) AS post_responded_trials,
       MAX(CASE WHEN measure_phase='post' THEN accuracy END)
         - MAX(CASE WHEN measure_phase='pre' THEN accuracy END) AS accuracy_delta,
       MAX(CASE WHEN measure_phase='post' THEN mean_rt_seconds END)
         - MAX(CASE WHEN measure_phase='pre' THEN mean_rt_seconds END) AS mean_rt_delta_seconds,
       CAST(NULL AS INT) AS age_years
FROM gold.v_nature_experiment_pre_post AS e
JOIN silver.v_nature_interruption_join_fields AS s
  ON s.source_participant_id=e.source_participant_id
GROUP BY e.source_id, e.source_participant_id, e.interrupt_group, e.task_code
HAVING COUNT_BIG(*)=2 AND COUNT_BIG(DISTINCT measure_phase)=2;
GO
-- Average *participant-level paired deltas*, not individual repeated trials.
CREATE OR ALTER VIEW gold.v_nature_interruption_paired_summary AS
SELECT source_id, interrupt_group, task_code,
       COUNT_BIG(*) AS paired_participant_count,
       AVG(accuracy_delta) AS avg_accuracy_delta,
       AVG(mean_rt_delta_seconds) AS avg_mean_rt_delta_seconds,
       COUNT(mean_rt_delta_seconds) AS paired_rt_participant_count
FROM gold.v_nature_interruption_paired
GROUP BY source_id, interrupt_group, task_code;
GO

-- Seconds-based tertiles are calculated within each task. Lower response time
-- means the 'high' speed group; these are not CRT scores or linked people.
CREATE OR ALTER VIEW gold.v_nature_interruption_rt_bands AS
WITH cutoffs AS (
  SELECT p.*,
         PERCENTILE_CONT(0.333333) WITHIN GROUP (ORDER BY post_mean_rt_seconds)
           OVER (PARTITION BY task_code) AS rt_one_third_seconds,
         PERCENTILE_CONT(0.666667) WITHIN GROUP (ORDER BY post_mean_rt_seconds)
           OVER (PARTITION BY task_code) AS rt_two_thirds_seconds
  FROM gold.v_nature_interruption_paired AS p
  WHERE post_mean_rt_seconds IS NOT NULL
)
SELECT cutoffs.*,
       CASE WHEN post_mean_rt_seconds <= rt_one_third_seconds THEN N'high'
            WHEN post_mean_rt_seconds <= rt_two_thirds_seconds THEN N'medium'
            ELSE N'low' END AS rt_performance_group
FROM cutoffs;
GO
