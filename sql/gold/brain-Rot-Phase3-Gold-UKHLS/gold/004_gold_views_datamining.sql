-- ============================================================================
-- Script: 004_gold_views_datamining.sql
-- Project: Brain Rot Data Warehouse
-- Phase: 3 - Gold Layer (UKHLS Dataset)
-- Source: gold.loneliness_trends_mart and Dimensions
-- Target Views:
--   1. gold.v_clustering_feature_matrix      (Feature matrix for K-Means / Clustering)
--   2. gold.v_association_rule_transactions  (Transaction format for Apriori / FP-Growth)
--   3. gold.v_loneliness_demographic_summary (Population-weighted research summary)
-- ============================================================================

USE BrainRot_DWH;
GO

SET NOCOUNT ON;

-- ============================================================================
-- 1. VIEW: gold.v_clustering_feature_matrix
-- Purpose: Analysis-ready feature matrix for unsupervised machine learning
-- (K-Means, Hierarchical Clustering, PCA, t-SNE)
-- Filters: Participants with valid mental health & loneliness scores (N = 14,528)
-- ============================================================================
IF OBJECT_ID(N'gold.v_clustering_feature_matrix', N'V') IS NOT NULL
    DROP VIEW gold.v_clustering_feature_matrix;
GO

CREATE VIEW gold.v_clustering_feature_matrix AS
SELECT
    m.pidp,
    m.wave_number,
    
    -- Demographics
    m.age,
    s.sex_label,
    a.age_band_label,
    a.life_stage,
    r.region_name,
    r.country,
    ms.marital_label,
    ms.is_partnered,
    e.ethnicity_broad,
    q.education_level,
    emp.employment_label,
    emp.is_economically_active,
    m.is_urban,
    m.is_full_time_job,
    m.num_children,
    m.net_monthly_income,

    -- Standardized Numeric Features for Clustering (0.0 to 1.0 or raw scale)
    m.loneliness_score,         -- 1 to 3
    m.isolation_score,          -- 1 to 3
    m.general_health_score,     -- 1 to 5
    m.ghq_likert_score,         -- 0 to 36
    m.ghq_caseness_score,       -- 0 to 12
    m.sf12_physical,            -- Continuous SF-12
    m.sf12_mental,              -- Continuous SF-12
    m.life_sat_mean,            -- 1.0 to 7.0

    -- 12 GHQ-12 Psychometric Dimensions
    m.ghq_concentration,
    m.ghq_sleep_loss,
    m.ghq_playing_useful_role,
    m.ghq_capable_decisions,
    m.ghq_constantly_strained,
    m.ghq_overcome_difficulties,
    m.ghq_enjoy_activities,
    m.ghq_face_up_problems,
    m.ghq_unhappy_depressed,
    m.ghq_losing_confidence,
    m.ghq_worthless,
    m.ghq_reasonably_happy,

    -- Labels & Classifications
    l.loneliness_label,
    iso.isolation_label,
    ghq.severity_label AS ghq_severity_label,
    h.health_label,

    -- Survey Weights for Weighted ML Algorithms
    m.weight_self_completion_lw,
    m.weight_individual_lw

FROM gold.loneliness_trends_mart m
INNER JOIN gold.dim_sex s ON m.sex_key = s.sex_key
INNER JOIN gold.dim_age_group a ON m.age_group_key = a.age_group_key
INNER JOIN gold.dim_region r ON m.region_key = r.region_key
INNER JOIN gold.dim_marital_status ms ON m.marital_key = ms.marital_key
INNER JOIN gold.dim_ethnicity e ON m.ethnicity_key = e.ethnicity_key
INNER JOIN gold.dim_qualification q ON m.qualification_key = q.qualification_key
INNER JOIN gold.dim_employment emp ON m.employment_key = emp.employment_key
INNER JOIN gold.dim_health_category h ON m.health_key = h.health_key
INNER JOIN gold.dim_loneliness_level l ON m.loneliness_key = l.loneliness_key
INNER JOIN gold.dim_isolation_level iso ON m.isolation_key = iso.isolation_key
INNER JOIN gold.dim_ghq_severity ghq ON m.ghq_severity_key = ghq.ghq_severity_key
WHERE m.loneliness_score IS NOT NULL
  AND m.isolation_score IS NOT NULL
  AND m.ghq_caseness_score IS NOT NULL;
GO

PRINT 'Created View: gold.v_clustering_feature_matrix';
GO

-- ============================================================================
-- 2. VIEW: gold.v_association_rule_transactions
-- Purpose: Formatted categorical itemsets for Association Rule Mining (Apriori)
-- Generates clean item lists per respondent (e.g., in Python mlxtend / R arules)
-- ============================================================================
IF OBJECT_ID(N'gold.v_association_rule_transactions', N'V') IS NOT NULL
    DROP VIEW gold.v_association_rule_transactions;
GO

CREATE VIEW gold.v_association_rule_transactions AS
SELECT
    m.pidp,
    m.wave_number,
    -- Binary items for Market Basket Analysis
    m.flag_lonely,
    m.flag_isolated,
    m.flag_distressed,
    m.flag_poor_health,
    m.flag_low_income,
    m.flag_young_adult,
    m.flag_elderly,
    m.flag_lives_alone_proxy,
    m.flag_economically_inactive,

    -- Categorical string descriptors for text-based rule mining
    s.sex_label,
    a.age_band_label,
    a.life_stage,
    l.loneliness_label,
    iso.isolation_label,
    ghq.severity_label AS distress_severity,
    h.health_broad AS health_status,
    q.education_level,
    ms.marital_label,
    r.region_name,

    -- Pre-assembled comma-separated transaction basket for direct ingestion
    CONCAT_WS(', ',
        CASE WHEN m.flag_lonely = 1 THEN 'Lonely' ELSE 'Not_Lonely' END,
        CASE WHEN m.flag_isolated = 1 THEN 'Socially_Isolated' ELSE 'Not_Isolated' END,
        CASE WHEN m.flag_distressed = 1 THEN 'Psychologically_Distressed' ELSE 'No_Distress' END,
        CASE WHEN m.flag_poor_health = 1 THEN 'Poor_Health' ELSE 'Good_Health' END,
        CASE WHEN m.flag_low_income = 1 THEN 'Low_Income' END,
        CASE WHEN m.flag_young_adult = 1 THEN 'Young_Adult' END,
        CASE WHEN m.flag_elderly = 1 THEN 'Elderly' END,
        CASE WHEN m.flag_lives_alone_proxy = 1 THEN 'Lives_Alone_Proxy' END,
        CASE WHEN m.flag_economically_inactive = 1 THEN 'Economically_Inactive' END,
        s.sex_label,
        a.life_stage
    ) AS transaction_basket

FROM gold.loneliness_trends_mart m
INNER JOIN gold.dim_sex s ON m.sex_key = s.sex_key
INNER JOIN gold.dim_age_group a ON m.age_group_key = a.age_group_key
INNER JOIN gold.dim_region r ON m.region_key = r.region_key
INNER JOIN gold.dim_marital_status ms ON m.marital_key = ms.marital_key
INNER JOIN gold.dim_qualification q ON m.qualification_key = q.qualification_key
INNER JOIN gold.dim_health_category h ON m.health_key = h.health_key
INNER JOIN gold.dim_loneliness_level l ON m.loneliness_key = l.loneliness_key
INNER JOIN gold.dim_isolation_level iso ON m.isolation_key = iso.isolation_key
INNER JOIN gold.dim_ghq_severity ghq ON m.ghq_severity_key = ghq.ghq_severity_key;
GO

PRINT 'Created View: gold.v_association_rule_transactions';
GO

-- ============================================================================
-- 3. VIEW: gold.v_loneliness_demographic_summary
-- Purpose: Aggregated, population-weighted summary for BI Dashboards & Reporting
-- Calculates unweighted and weighted prevalence rates for loneliness and distress
-- ============================================================================
IF OBJECT_ID(N'gold.v_loneliness_demographic_summary', N'V') IS NOT NULL
    DROP VIEW gold.v_loneliness_demographic_summary;
GO

CREATE VIEW gold.v_loneliness_demographic_summary AS
SELECT
    a.age_band_label,
    a.life_stage,
    s.sex_label,
    r.region_name,
    r.country,
    COUNT(*) AS total_sample_size,

    -- Unweighted Prevalence Counts & Percentages
    SUM(CAST(m.flag_lonely AS INT)) AS count_lonely,
    CAST(ROUND(AVG(CAST(m.flag_lonely AS FLOAT)) * 100.0, 2) AS DECIMAL(5,2)) AS pct_lonely_unweighted,

    SUM(CAST(m.flag_isolated AS INT)) AS count_isolated,
    CAST(ROUND(AVG(CAST(m.flag_isolated AS FLOAT)) * 100.0, 2) AS DECIMAL(5,2)) AS pct_isolated_unweighted,

    SUM(CAST(m.flag_distressed AS INT)) AS count_distressed,
    CAST(ROUND(AVG(CAST(m.flag_distressed AS FLOAT)) * 100.0, 2) AS DECIMAL(5,2)) AS pct_distressed_unweighted,

    -- Weighted Prevalence (Accounting for survey design & attrition)
    CAST(ROUND(
        SUM(CAST(m.flag_lonely AS INT) * m.weight_self_completion_lw) * 100.0 / NULLIF(SUM(m.weight_self_completion_lw), 0)
    , 2) AS DECIMAL(5,2)) AS pct_lonely_weighted,

    CAST(ROUND(
        SUM(CAST(m.flag_isolated AS INT) * m.weight_self_completion_lw) * 100.0 / NULLIF(SUM(m.weight_self_completion_lw), 0)
    , 2) AS DECIMAL(5,2)) AS pct_isolated_weighted,

    CAST(ROUND(
        SUM(CAST(m.flag_distressed AS INT) * m.weight_self_completion_lw) * 100.0 / NULLIF(SUM(m.weight_self_completion_lw), 0)
    , 2) AS DECIMAL(5,2)) AS pct_distressed_weighted,

    -- Average Scores
    CAST(ROUND(AVG(m.ghq_likert_score * 1.0), 2) AS DECIMAL(4,2)) AS avg_ghq_likert,
    CAST(ROUND(AVG(m.life_sat_mean * 1.0), 2) AS DECIMAL(4,2)) AS avg_life_satisfaction,
    CAST(ROUND(AVG(m.net_monthly_income * 1.0), 2) AS DECIMAL(10,2)) AS avg_monthly_income

FROM gold.loneliness_trends_mart m
INNER JOIN gold.dim_age_group a ON m.age_group_key = a.age_group_key
INNER JOIN gold.dim_sex s ON m.sex_key = s.sex_key
INNER JOIN gold.dim_region r ON m.region_key = r.region_key
GROUP BY
    a.age_band_label,
    a.life_stage,
    s.sex_label,
    r.region_name,
    r.country;
GO

PRINT 'Created View: gold.v_loneliness_demographic_summary';
GO

PRINT '===================================================';
PRINT 'All Gold Layer Data Mining Views Successfully Created!';
PRINT '===================================================';
GO
