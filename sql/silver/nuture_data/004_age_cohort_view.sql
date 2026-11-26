USE [db_nuture];
GO
-- The independent experiment has no documented participant ages.
CREATE OR ALTER VIEW silver.v_nature_mendeley_age_18 AS
SELECT s.* FROM silver.nature_mendeley_survey AS s WHERE s.age_years = 18;
GO
