USE [main-db];
GO
-- Compatibility name for reports. The integration and question provenance live
-- in Silver; parent age describes the reported child, not the respondent.
CREATE OR ALTER VIEW gold.v_cross_study_age_staging AS
SELECT source_id, source_response_id AS source_person_id, wave_number,
       respondent_type, age_subject, age_years,
       measure_definition_version AS age_measure_version,
       measure_type, unit, question_text, source_column, source_answer
FROM silver.v_integrated_age_measure;
GO
-- Source and age-subject are part of the grouping. No unlike media measures
-- are averaged or converted in this cross-study summary.
CREATE OR ALTER VIEW gold.v_cross_study_age_summary AS
SELECT source_id, respondent_type, age_subject, age_years,
       age_measure_version, measure_type, unit, COUNT_BIG(*) AS response_count
FROM gold.v_cross_study_age_staging
GROUP BY source_id, respondent_type, age_subject, age_years,
         age_measure_version, measure_type, unit;
GO
