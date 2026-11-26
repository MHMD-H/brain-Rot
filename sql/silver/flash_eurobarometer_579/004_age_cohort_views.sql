USE db_fl579;
GO
-- The CSV Bronze load carries Stata value labels; accept only the documented
-- sd2 codes or their exact labels. Parent d1 is the parent's age, not this age.
CREATE OR ALTER VIEW silver.v_eb_youth_16_18 AS
SELECT s.*, CASE LTRIM(RTRIM(s.response_sd2))
    WHEN N'4' THEN 16 WHEN N'16 years old' THEN 16
    WHEN N'5' THEN 17 WHEN N'17 years old' THEN 17
    WHEN N'6' THEN 18 WHEN N'18 years old' THEN 18 END AS age_years
FROM silver.eb_fl579_youths AS s
WHERE LTRIM(RTRIM(s.response_sd2)) IN (N'4',N'5',N'6',N'16 years old',N'17 years old',N'18 years old');
GO
CREATE OR ALTER VIEW silver.v_eb_parent_reported_child_16_18 AS
SELECT s.*, CASE LTRIM(RTRIM(s.response_sd2))
    WHEN N'4' THEN 16 WHEN N'16 years old' THEN 16
    WHEN N'5' THEN 17 WHEN N'17 years old' THEN 17
    WHEN N'6' THEN 18 WHEN N'18 years old' THEN 18 END AS age_years
FROM silver.eb_fl579_parents AS s
WHERE LTRIM(RTRIM(s.response_sd2)) IN (N'4',N'5',N'6',N'16 years old',N'17 years old',N'18 years old');
GO
