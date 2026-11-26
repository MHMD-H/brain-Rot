USE [db_fl579];
GO
-- Read-only validation. Run after FL579 Gold 004, UKHLS Gold 005 and
-- Nature Gold 004; all databases must be on the same SQL Server instance.
SET NOCOUNT ON;

SELECT N'FL579 youth' AS mart, COUNT_BIG(*) AS rows FROM gold.v_eb_youth_16_18
UNION ALL SELECT N'FL579 parent', COUNT_BIG(*) FROM gold.v_eb_parent_reported_child_16_18
UNION ALL SELECT N'UKHLS Wave 15', COUNT_BIG(*) FROM [db_uhkl].gold.v_ukhls_16_18
UNION ALL SELECT N'experiment pre/post', COUNT_BIG(*) FROM [db_nuture].gold.v_nature_experiment_pre_post
UNION ALL SELECT N'experiment paired', COUNT_BIG(*) FROM [db_nuture].gold.v_nature_interruption_paired;

IF (SELECT COUNT_BIG(*) FROM gold.v_eb_youth_16_18)<>
   (SELECT COUNT_BIG(*) FROM silver.v_eb_youth_16_18)
 OR (SELECT COUNT_BIG(*) FROM gold.v_eb_parent_reported_child_16_18)<>
   (SELECT COUNT_BIG(*) FROM silver.v_eb_parent_reported_child_16_18)
 OR (SELECT COUNT_BIG(*) FROM [db_uhkl].gold.v_ukhls_16_18)<>
   (SELECT COUNT_BIG(*) FROM [db_uhkl].silver.v_ukhls_16_18)
    THROW 51100, 'Cohort-to-mart row reconciliation failed.', 1;

IF EXISTS (SELECT 1 FROM gold.v_eb_youth_16_18 GROUP BY source_person_id HAVING COUNT_BIG(*)<>1)
 OR EXISTS (SELECT 1 FROM gold.v_eb_parent_reported_child_16_18 GROUP BY source_person_id HAVING COUNT_BIG(*)<>1)
 OR EXISTS (SELECT 1 FROM [db_uhkl].gold.v_ukhls_16_18
            GROUP BY source_person_id,wave_number HAVING COUNT_BIG(*)<>1)
 OR EXISTS (SELECT 1 FROM [db_nuture].gold.v_nature_experiment_pre_post
            GROUP BY source_participant_id,task_code,measure_phase HAVING COUNT_BIG(*)<>1)
 OR EXISTS (SELECT 1 FROM [db_nuture].gold.v_nature_interruption_paired
            GROUP BY source_participant_id,task_code HAVING COUNT_BIG(*)<>1)
    THROW 51101, 'Duplicate mart grain.', 1;

IF EXISTS (SELECT 1 FROM gold.v_eb_youth_16_18
           WHERE age_years NOT BETWEEN 16 AND 18
              OR social_media_minutes_school_day < 0 OR social_media_minutes_school_day > 1440
              OR school_day_screen_minutes < 0 OR school_day_screen_minutes > 1440
              OR perceived_impact_ordinal NOT BETWEEN 1 AND 5)
 OR EXISTS (SELECT 1 FROM gold.v_eb_parent_reported_child_16_18
            WHERE reported_child_age_years NOT BETWEEN 16 AND 18
               OR school_day_screen_minutes < 0 OR school_day_screen_minutes > 1440
               OR child_perceived_impact_ordinal NOT BETWEEN 1 AND 5)
 OR EXISTS (SELECT 1 FROM [db_uhkl].gold.v_ukhls_16_18
            WHERE age_years NOT BETWEEN 16 AND 18 OR social_media_hours IS NOT NULL)
 OR EXISTS (SELECT 1 FROM [db_nuture].gold.v_nature_experiment_pre_post
            WHERE age_years IS NOT NULL OR accuracy NOT BETWEEN 0 AND 1
               OR mean_rt_seconds < 0 OR total_trials_count < responded_trials_count)
    THROW 51102, 'Invalid cohort, measure, or population.', 1;

IF EXISTS (SELECT 1 FROM gold.fact_eb_youths_survey f
           LEFT JOIN gold.dim_eb_youths_participants d ON f.participant_key=d.participant_key
           WHERE d.participant_key IS NULL)
 OR EXISTS (SELECT 1 FROM gold.fact_eb_parents_survey f
            LEFT JOIN gold.dim_eb_parents_participants d ON f.participant_key=d.participant_key
            WHERE d.participant_key IS NULL)
 OR EXISTS (SELECT 1 FROM [db_nuture].gold.fact_nature_task_performance f
            LEFT JOIN [db_nuture].gold.dim_nature_participant p ON f.participant_sk=p.participant_sk
            LEFT JOIN [db_nuture].gold.dim_nature_task_phase t ON f.task_phase_sk=t.task_phase_sk
            WHERE p.participant_sk IS NULL OR t.task_phase_sk IS NULL)
    THROW 51103, 'Orphan dimension key.', 1;

-- Source-question lineage and response-level measure reconstruction.
IF EXISTS (SELECT 1 FROM gold.v_eb_youth_16_18 m
           JOIN silver.v_eb_youth_16_18 s ON s.participant_id=m.source_person_id
           WHERE m.perceived_impact_source_column<>N'q7'
              OR m.perceived_impact_source_answer<>s.response_q7
              OR m.social_media_duration_source_columns<>N'q3_2_hr + q3_2_min'
              OR m.social_media_minutes_school_day<>
                 CASE WHEN s.response_q3_2_hr BETWEEN 0 AND 24 AND s.response_q3_2_min BETWEEN 0 AND 60
                           AND s.response_q3_2_hr*60+s.response_q3_2_min<=1440
                      THEN CAST(s.response_q3_2_hr*60+s.response_q3_2_min AS DECIMAL(8,1)) END
              OR (m.social_media_minutes_school_day IS NULL AND
                  s.response_q3_2_hr BETWEEN 0 AND 24 AND s.response_q3_2_min BETWEEN 0 AND 60
                  AND s.response_q3_2_hr*60+s.response_q3_2_min<=1440))
 OR EXISTS (SELECT 1 FROM gold.v_eb_parent_reported_child_16_18 m
            JOIN silver.v_eb_parent_reported_child_16_18 s ON s.participant_id=m.source_person_id
            WHERE m.sd2_source_response<>s.response_sd2
               OR m.child_social_media_use_source_answer<>s.response_dx1
               OR m.child_perceived_impact_source_answer<>s.response_q6)
    THROW 51104, 'FL579 source-question-to-mart lineage failed.', 1;

IF EXISTS (SELECT 1 FROM gold.v_eb_youth_16_18 m
           JOIN bronze.eb_fl579_youths b ON b.uniqid=m.source_person_id
           WHERE ISNULL(m.perceived_impact_source_answer,N'<missing>')<>
                 ISNULL(NULLIF(LTRIM(RTRIM(b.q7)),N''),N'<missing>')
              OR (TRY_CONVERT(DECIMAL(4,1),b.q3_2_hr) BETWEEN 0 AND 24
                  AND TRY_CONVERT(DECIMAL(4,1),b.q3_2_min) BETWEEN 0 AND 60
                  AND TRY_CONVERT(DECIMAL(4,1),b.q3_2_hr)*60
                    +TRY_CONVERT(DECIMAL(4,1),b.q3_2_min)<=1440
                  AND m.social_media_minutes_school_day<>
                    TRY_CONVERT(DECIMAL(4,1),b.q3_2_hr)*60
                    +TRY_CONVERT(DECIMAL(4,1),b.q3_2_min)))
 OR EXISTS (SELECT 1 FROM gold.v_eb_parent_reported_child_16_18 m
            JOIN bronze.eb_fl579_parents b ON b.uniqid=m.source_person_id
            WHERE ISNULL(m.child_perceived_impact_source_answer,N'<missing>')<>
                  ISNULL(NULLIF(LTRIM(RTRIM(b.q6)),N''),N'<missing>')
               OR ISNULL(m.sd2_source_response,N'<missing>')<>
                  ISNULL(NULLIF(LTRIM(RTRIM(b.sd2)),N''),N'<missing>'))
    THROW 51106, 'Bronze question-to-Gold answer lineage failed.', 1;

IF (SELECT COUNT_BIG(*) FROM [db_nuture].gold.v_nature_experiment_pre_post)<>
   (SELECT COUNT_BIG(*) FROM [db_nuture].gold.fact_nature_task_performance f
    JOIN [db_nuture].gold.dim_nature_task_phase t ON t.task_phase_sk=f.task_phase_sk
    WHERE t.measure_phase IN ('pre','post'))
 OR EXISTS (SELECT 1 FROM [db_nuture].gold.v_nature_interruption_paired
            WHERE accuracy_delta NOT BETWEEN -1 AND 1
               OR pre_trials < pre_responded_trials OR post_trials < post_responded_trials)
    THROW 51105, 'Experiment fact-to-view reconciliation or paired measure failed.', 1;

SELECT N'youth q3_2 + q7' AS measure_pair,
       COUNT_BIG(*) AS cohort_rows,
       COUNT(social_media_minutes_school_day) AS valid_duration_rows,
       COUNT(perceived_impact_ordinal) AS valid_perceived_impact_rows,
       SUM(CASE WHEN social_media_minutes_school_day IS NOT NULL
                 AND perceived_impact_ordinal IS NOT NULL THEN 1 ELSE 0 END) AS association_ready_rows
FROM gold.v_eb_youth_16_18;

SELECT N'parent Q2 + Q6' AS measure_pair,
       COUNT_BIG(*) AS cohort_rows,
       COUNT(school_day_screen_minutes) AS valid_estimate_rows,
       COUNT(child_perceived_impact_ordinal) AS valid_perceived_impact_rows
FROM gold.v_eb_parent_reported_child_16_18;

SELECT interrupt_group,task_code,paired_participant_count,
       avg_accuracy_delta,avg_mean_rt_delta_seconds,paired_rt_participant_count
FROM [db_nuture].gold.v_nature_interruption_paired_summary;
GO
