USE [db_fl579];
GO
-- One source-local response per row. Age is the only shared numeric measure.
-- Parent age refers to the reported child; it remains a distinct population.
CREATE OR ALTER VIEW silver.v_integrated_age_measure AS
SELECT CAST(N'FL579_youth_v1.0.0' AS NVARCHAR(40)) AS source_id,
       CAST(y.participant_id AS NVARCHAR(255)) AS source_response_id,
       CAST(NULL AS INT) AS wave_number,
       CAST(N'youth_respondent' AS NVARCHAR(40)) AS respondent_type,
       CAST(N'respondent' AS NVARCHAR(30)) AS age_subject,
       y.age_years,
       CAST(N'age_years' AS NVARCHAR(40)) AS measure_type,
       CAST(N'years' AS NVARCHAR(20)) AS unit,
       CAST(N'sd2/ZA9166_v1.0.0' AS NVARCHAR(100)) AS measure_definition_version,
       CAST(N'SD2. How old are you?' AS NVARCHAR(200)) AS question_text,
       CAST(N'sd2' AS NVARCHAR(30)) AS source_column,
       CAST(y.response_sd2 AS NVARCHAR(255)) AS source_answer
FROM silver.v_eb_youth_16_18 y
UNION ALL
SELECT N'FL579_parent_v1.0.0', CAST(p.participant_id AS NVARCHAR(255)), NULL,
       N'parent_respondent', N'reported_child', p.age_years, N'age_years', N'years',
       N'sd2/ZA9166_v1.0.0', N'SD2. How old is your child?', N'sd2', CAST(p.response_sd2 AS NVARCHAR(255))
FROM silver.v_eb_parent_reported_child_16_18 p
UNION ALL
SELECT N'UKHLS_wave15', CAST(u.pidp AS NVARCHAR(255)), CAST(u.wave_number AS INT),
       N'person_wave_respondent', N'respondent', u.age_years, N'age_years', N'years',
       N'o_age_dv/wave15', N'Age derived from interview and birth dates (o_age_dv)',
       N'o_age_dv', CAST(u.age_dv AS NVARCHAR(255))
FROM [db_uhkl].silver.v_ukhls_16_18 u
UNION ALL
SELECT N'Mendeley_survey', CAST(m.participant_id AS NVARCHAR(255)), NULL,
       N'survey_respondent', N'respondent', m.age_years, N'age_years', N'years',
       N'Age/source_release_unverified', N'Age (source field; full item wording unverified)',
       N'Age', CAST(m.age_years AS NVARCHAR(255))
FROM [db_nuture].silver.v_nature_mendeley_age_18 m;
GO
