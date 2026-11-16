

USE dm_project_dw;
GO

-- ------------------------------------------------------------------------------
-- Check 1: Uniqueness of Surrogate Keys in Dimensions (Expectation: 0 rows)
-- ------------------------------------------------------------------------------
SELECT participant_key, COUNT(*) AS duplicate_count
FROM gold.dim_eb_youths_participants
GROUP BY participant_key
HAVING COUNT(*) > 1;

SELECT participant_key, COUNT(*) AS duplicate_count
FROM gold.dim_eb_parents_participants
GROUP BY participant_key
HAVING COUNT(*) > 1;
GO

-- ------------------------------------------------------------------------------
-- Check 2: Referential Integrity (Orphan Keys in Fact Tables - Expectation: 0 rows)
-- ------------------------------------------------------------------------------
SELECT f.*
FROM gold.fact_eb_youths_survey f
LEFT JOIN gold.dim_eb_youths_participants d
    ON f.participant_key = d.participant_key
WHERE d.participant_key IS NULL;

SELECT f.*
FROM gold.fact_eb_parents_survey f
LEFT JOIN gold.dim_eb_parents_participants d
    ON f.participant_key = d.participant_key
WHERE d.participant_key IS NULL;
GO

-- ------------------------------------------------------------------------------
-- Check 3: Silver vs Gold Row Count Reconciliation (Expectation: PASS for both)
-- ------------------------------------------------------------------------------
SELECT 
    'Eurobarometer FL579 Youths' AS study,
    (SELECT COUNT(*) FROM silver.eb_fl579_youths) AS silver_rows,
    (SELECT COUNT(*) FROM gold.fact_eb_youths_survey) AS gold_fact_rows,
    CASE 
        WHEN (SELECT COUNT(*) FROM silver.eb_fl579_youths) = (SELECT COUNT(*) FROM gold.fact_eb_youths_survey) 
        THEN 'PASS' ELSE 'FAIL' 
    END AS status

UNION ALL

SELECT 
    'Eurobarometer FL579 Parents' AS study,
    (SELECT COUNT(*) FROM silver.eb_fl579_parents) AS silver_rows,
    (SELECT COUNT(*) FROM gold.fact_eb_parents_survey) AS gold_fact_rows,
    CASE 
        WHEN (SELECT COUNT(*) FROM silver.eb_fl579_parents) = (SELECT COUNT(*) FROM gold.fact_eb_parents_survey) 
        THEN 'PASS' ELSE 'FAIL' 
    END AS status;
GO