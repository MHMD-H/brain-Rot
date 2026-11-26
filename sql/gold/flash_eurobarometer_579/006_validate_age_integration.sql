USE db_fl579;
GO
-- All counts are live database results; zero in each defect column is required.
SELECT N'FL579 youth' AS source_id, (SELECT COUNT_BIG(*) FROM silver.eb_fl579_youths) AS silver_all,
 (SELECT COUNT_BIG(*) FROM silver.v_eb_youth_16_18) AS silver_age_cohort,
 (SELECT COUNT_BIG(*) FROM gold.v_eb_youth_16_18) AS gold_age_cohort
UNION ALL SELECT N'FL579 parent', (SELECT COUNT_BIG(*) FROM silver.eb_fl579_parents),
 (SELECT COUNT_BIG(*) FROM silver.v_eb_parent_reported_child_16_18),
 (SELECT COUNT_BIG(*) FROM gold.v_eb_parent_reported_child_16_18)
UNION ALL SELECT N'UKHLS Wave 15', (SELECT COUNT_BIG(*) FROM [db_uhkl].silver.ukhls_person_wave),
 (SELECT COUNT_BIG(*) FROM [db_uhkl].silver.v_ukhls_16_18),
 (SELECT COUNT_BIG(*) FROM [db_uhkl].gold.v_ukhls_16_18)
UNION ALL SELECT N'Mendeley survey', (SELECT COUNT_BIG(*) FROM [db_nuture].silver.nature_mendeley_survey),
 (SELECT COUNT_BIG(*) FROM [db_nuture].silver.v_nature_mendeley_age_18),
 (SELECT COUNT_BIG(*) FROM [db_nuture].gold.v_nature_mendeley_age_18);
GO
-- Full Gold facts remain unchanged; compare each fact with its full Silver source.
SELECT N'FL579 youth' AS source_id, (SELECT COUNT_BIG(*) FROM silver.eb_fl579_youths) AS silver_rows,
 (SELECT COUNT_BIG(*) FROM gold.fact_eb_youths_survey) AS gold_fact_rows
UNION ALL SELECT N'FL579 parent', (SELECT COUNT_BIG(*) FROM silver.eb_fl579_parents),
 (SELECT COUNT_BIG(*) FROM gold.fact_eb_parents_survey)
UNION ALL SELECT N'UKHLS Wave 15', (SELECT COUNT_BIG(*) FROM [db_uhkl].silver.ukhls_person_wave),
 (SELECT COUNT_BIG(*) FROM [db_uhkl].gold.loneliness_trends_mart)
UNION ALL SELECT N'Mendeley survey', (SELECT COUNT_BIG(*) FROM [db_nuture].silver.nature_mendeley_survey),
 (SELECT COUNT_BIG(*) FROM [db_nuture].gold.fact_nature_mendeley_cognition);
GO
SELECT source_id, COUNT_BIG(*) AS integrated_rows,
 COUNT_BIG(DISTINCT CONCAT(source_person_id,N'|',COALESCE(CONVERT(NVARCHAR(10),wave_number),N'-'))) AS distinct_source_keys,
 SUM(CASE WHEN age_years NOT BETWEEN 16 AND 18 THEN 1 ELSE 0 END) AS invalid_ages
FROM gold.v_cross_study_age_staging GROUP BY source_id;
GO
SELECT source_id, COUNT_BIG(*) AS duplicate_keys FROM (
 SELECT source_id, source_person_id, wave_number
 FROM gold.v_cross_study_age_staging
 GROUP BY source_id, source_person_id, wave_number HAVING COUNT_BIG(*) > 1
) AS d GROUP BY source_id;
GO
SELECT N'youth' AS fact_name, COUNT_BIG(*) AS orphan_facts
FROM gold.fact_eb_youths_survey AS f LEFT JOIN gold.dim_eb_youths_participants AS d ON d.participant_key=f.participant_key
WHERE d.participant_key IS NULL
UNION ALL SELECT N'parent', COUNT_BIG(*)
FROM gold.fact_eb_parents_survey AS f LEFT JOIN gold.dim_eb_parents_participants AS d ON d.participant_key=f.participant_key
WHERE d.participant_key IS NULL;
GO
-- A fact row must represent one source response. The existing fact table has
-- no declared unique constraint on participant_id, so check the live load.
SELECT N'youth' AS fact_name, COUNT_BIG(*) AS duplicate_response_keys
FROM (SELECT participant_id FROM gold.fact_eb_youths_survey
      GROUP BY participant_id HAVING COUNT_BIG(*) > 1) AS d
UNION ALL SELECT N'parent', COUNT_BIG(*)
FROM (SELECT participant_id FROM gold.fact_eb_parents_survey
      GROUP BY participant_id HAVING COUNT_BIG(*) > 1) AS d;
GO
-- Invalid or missing hour/minute parts remain NULL in the reporting measure.
SELECT N'youth' AS respondent_type, COUNT_BIG(*) AS invalid_screen_minutes
FROM gold.v_eb_youth_16_18
WHERE school_day_screen_minutes < 0 OR school_day_screen_minutes > 1499
UNION ALL SELECT N'parent', COUNT_BIG(*)
FROM gold.v_eb_parent_reported_child_16_18
WHERE school_day_screen_minutes < 0 OR school_day_screen_minutes > 1499;
GO
SELECT N'UKHLS pidp-wave' AS fact_name, COUNT_BIG(*) AS duplicate_grains
FROM (SELECT pidp,wave_number FROM [db_uhkl].gold.loneliness_trends_mart
      GROUP BY pidp,wave_number HAVING COUNT_BIG(*)>1) AS d
UNION ALL SELECT N'Mendeley respondent', COUNT_BIG(*)
FROM (SELECT respondent_sk FROM [db_nuture].gold.fact_nature_mendeley_cognition
      GROUP BY respondent_sk HAVING COUNT_BIG(*)>1) AS d
UNION ALL SELECT N'experiment participant-task-phase', COUNT_BIG(*)
FROM (SELECT participant_sk,task_phase_sk FROM [db_nuture].gold.fact_nature_task_performance
      GROUP BY participant_sk,task_phase_sk HAVING COUNT_BIG(*)>1) AS d;
GO
SELECT N'Mendeley' AS fact_name, COUNT_BIG(*) AS orphan_facts
FROM [db_nuture].gold.fact_nature_mendeley_cognition AS f
LEFT JOIN [db_nuture].gold.dim_nature_mendeley_respondent AS d ON d.respondent_sk=f.respondent_sk
WHERE d.respondent_sk IS NULL
UNION ALL SELECT N'experiment participant', COUNT_BIG(*)
FROM [db_nuture].gold.fact_nature_task_performance AS f
LEFT JOIN [db_nuture].gold.dim_nature_participant AS d ON d.participant_sk=f.participant_sk
WHERE d.participant_sk IS NULL
UNION ALL SELECT N'experiment phase', COUNT_BIG(*)
FROM [db_nuture].gold.fact_nature_task_performance AS f
LEFT JOIN [db_nuture].gold.dim_nature_task_phase AS d ON d.task_phase_sk=f.task_phase_sk
WHERE d.task_phase_sk IS NULL;
GO
SELECT N'parent sd2 to Gold' AS lineage_check,
 COUNT_BIG(*) AS matched_rows,
 SUM(CASE WHEN g.reported_child_age_years=18 AND g.age_question_text=N'SD2. How old is your child?'
              AND g.age_answer_label=N'18 years old' THEN 1 ELSE 0 END) AS age_18_display_rows
FROM bronze.eb_fl579_parents AS b
JOIN silver.v_eb_parent_reported_child_16_18 AS s ON s.participant_id=b.uniqid
JOIN gold.v_eb_parent_reported_child_16_18 AS g ON g.source_person_id=s.participant_id;
GO

-- Fail the run when any core reconciliation or relationship check is nonzero.
-- No fixed historical row count is assumed; each result uses the loaded data.
IF (SELECT COUNT_BIG(*) FROM silver.v_integrated_age_measure) <>
   (SELECT COUNT_BIG(*) FROM silver.v_eb_youth_16_18) +
   (SELECT COUNT_BIG(*) FROM silver.v_eb_parent_reported_child_16_18) +
   (SELECT COUNT_BIG(*) FROM [db_uhkl].silver.v_ukhls_16_18) +
   (SELECT COUNT_BIG(*) FROM [db_nuture].silver.v_nature_mendeley_age_18)
    THROW 51000, 'Integrated age row count does not reconcile with Silver cohorts.', 1;
IF EXISTS (SELECT 1 FROM silver.v_integrated_age_measure
           WHERE age_years NOT BETWEEN 16 AND 18 OR source_response_id IS NULL
              OR unit <> N'years' OR measure_type <> N'age_years')
    THROW 51001, 'Invalid integrated age, identity, or unit.', 1;
IF EXISTS (SELECT 1 FROM silver.v_integrated_age_measure
           GROUP BY source_id, source_response_id, wave_number HAVING COUNT_BIG(*) > 1)
    THROW 51002, 'Duplicate integrated source-local response key.', 1;
IF EXISTS (SELECT 1 FROM gold.fact_eb_youths_survey f
           LEFT JOIN gold.dim_eb_youths_participants d ON d.participant_key=f.participant_key
           WHERE d.participant_key IS NULL)
    OR EXISTS (SELECT 1 FROM gold.fact_eb_parents_survey f
           LEFT JOIN gold.dim_eb_parents_participants d ON d.participant_key=f.participant_key
           WHERE d.participant_key IS NULL)
    THROW 51003, 'Orphan FL579 Gold fact.', 1;
IF (SELECT COUNT_BIG(*) FROM silver.v_eb_youth_16_18) <>
   (SELECT COUNT_BIG(*) FROM gold.v_eb_youth_16_18)
    OR (SELECT COUNT_BIG(*) FROM silver.v_eb_parent_reported_child_16_18) <>
       (SELECT COUNT_BIG(*) FROM gold.v_eb_parent_reported_child_16_18)
    OR (SELECT COUNT_BIG(*) FROM silver.eb_fl579_youths) <>
       (SELECT COUNT_BIG(*) FROM gold.fact_eb_youths_survey)
    OR (SELECT COUNT_BIG(*) FROM silver.eb_fl579_parents) <>
       (SELECT COUNT_BIG(*) FROM gold.fact_eb_parents_survey)
    THROW 51004, 'FL579 Silver-to-Gold reconciliation failed.', 1;
IF (SELECT COUNT_BIG(*) FROM [db_uhkl].silver.v_ukhls_16_18) <>
   (SELECT COUNT_BIG(*) FROM [db_uhkl].gold.v_ukhls_16_18)
   OR (SELECT COUNT_BIG(*) FROM [db_nuture].silver.v_nature_mendeley_age_18) <>
      (SELECT COUNT_BIG(*) FROM [db_nuture].gold.v_nature_mendeley_age_18)
   OR (SELECT COUNT_BIG(*) FROM [db_uhkl].silver.ukhls_person_wave) <>
      (SELECT COUNT_BIG(*) FROM [db_uhkl].gold.loneliness_trends_mart)
   OR (SELECT COUNT_BIG(*) FROM [db_nuture].silver.nature_mendeley_survey) <>
      (SELECT COUNT_BIG(*) FROM [db_nuture].gold.fact_nature_mendeley_cognition)
    THROW 51005, 'UKHLS or Mendeley Silver-to-Gold reconciliation failed.', 1;
IF EXISTS (SELECT 1 FROM silver.v_eb_parent_reported_child_16_18 s
           JOIN gold.v_eb_parent_reported_child_16_18 g
             ON g.source_person_id=s.participant_id
           WHERE s.age_years=18 AND
                (g.age_question_text<>N'SD2. How old is your child?'
                 OR g.age_answer_label<>N'18 years old'
                 OR LTRIM(RTRIM(g.sd2_source_response)) NOT IN (N'6',N'18 years old')))
    THROW 51006, 'Parent sd2 age-18 question-to-mart lineage failed.', 1;
GO
-- Run existing source validators too: 003_gold_quality_checks.sql,
-- 003_validate_gold_ukhls.sql, and 003_validate_nature_gold.sql.
