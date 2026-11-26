USE [db_uhkl];
GO
CREATE OR ALTER VIEW silver.v_ukhls_16_18 AS
SELECT s.*, s.age_dv AS age_years
FROM silver.ukhls_person_wave AS s
WHERE s.age_dv BETWEEN 16 AND 18;
GO
