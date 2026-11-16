

USE dm_project_dw;
GO

-- ----------------------------------------------------------------------------
-- Check 1: Uniqueness of Surrogate Keys in Dimensions (Expectation: No results)
-- ----------------------------------------------------------------------------
SELECT participant_key, COUNT(*) AS duplicate_count
FROM gold.dim_ukhls_participants
GROUP BY participant_key
HAVING COUNT(*) > 1;

SELECT participant_key, COUNT(*) AS duplicate_count
FROM gold.dim_eb_youths_participants
GROUP BY participant_key
HAVING COUNT(*) > 1;

-- ----------------------------------------------------------------------------
-- Check 2: Referential Integrity (Orphan Keys in Fact Tables - Expectation: 0 rows)
-- ----------------------------------------------------------------------------
SELECT f.*
FROM gold.fact_ukhls_wave15 f
LEFT JOIN gold.dim_ukhls_participants d
    ON f.participant_key = d.participant_key
WHERE d.participant_key IS NULL;

SELECT f.*
FROM gold.fact_eb_youths_survey f
LEFT JOIN gold.dim_eb_youths_participants d
    ON f.participant_key = d.participant_key
WHERE d.participant_key IS NULL;

-- ----------------------------------------------------------------------------
-- Check 3: Silver vs Gold Row Count Reconciliation
-- ----------------------------------------------------------------------------
SELECT 
    'UKHLS Wave 15' AS study,
    (SELECT COUNT(*) FROM silver.ukhls_person_wave WHERE wave_number = 15) AS silver_rows,
    (SELECT COUNT(*) FROM gold.fact_ukhls_wave15) AS gold_fact_rows,
    CASE 
        WHEN (SELECT COUNT(*) FROM silver.ukhls_person_wave WHERE wave_number = 15) = (SELECT COUNT(*) FROM gold.fact_ukhls_wave15) 
        THEN 'PASS' ELSE 'FAIL' 
    END AS status

UNION ALL

SELECT 
    'Eurobarometer FL579 Youths' AS study,
    (SELECT COUNT(*) FROM silver.eb_fl579_youths) AS silver_rows,
    (SELECT COUNT(*) FROM gold.fact_eb_youths_survey) AS gold_fact_rows,
    CASE 
        WHEN (SELECT COUNT(*) FROM silver.eb_fl579_youths) = (SELECT COUNT(*) FROM gold.fact_eb_youths_survey) 
        THEN 'PASS' ELSE 'FAIL' 
    END AS status;

-- ----------------------------------------------------------------------------
-- Check 4: Verify Cross-Study Summary View Output
-- ----------------------------------------------------------------------------
SELECT TOP 20 * FROM gold.vw_cross_study_summary;
GO