USE [main-db];
GO
CREATE OR ALTER VIEW silver.v_ukhls_16_18 AS
SELECT s.*, s.age_dv AS age_years,
       CASE s.sex WHEN 1 THEN N'male' WHEN 2 THEN N'female'
            ELSE N'unknown' END AS gender_group,
       CASE WHEN s.government_office_region BETWEEN 1 AND 12 THEN N'GB' END AS country,
       CAST(NULL AS DECIMAL(10,4)) AS usage_hours
FROM silver.ukhls_person_wave AS s
WHERE s.age_dv BETWEEN 16 AND 18;
GO
