USE [main-db];
GO

-- ============================================================================
-- Script: 001_create_gold_ukhls.sql
-- Project: Brain Rot Data Warehouse
-- Phase: 3 - Gold Layer (UKHLS Dataset)
-- Gold Mart: gold.loneliness_trends_mart
-- Source: silver.ukhls_person_wave (Wave 15)
-- Objects Created:
--   1. gold.dim_sex               (Dimension: Biological Sex)
--   2. gold.dim_age_group         (Dimension: Age Bands)
--   3. gold.dim_region            (Dimension: UK Government Office Regions)
--   4. gold.dim_marital_status    (Dimension: Marital / Civil Partnership Status)
--   5. gold.dim_ethnicity         (Dimension: ONS Harmonised Ethnicity Groups)
--   6. gold.dim_qualification     (Dimension: Highest Educational Qualification)
--   7. gold.dim_employment        (Dimension: Economic Activity / Employment Status)
--   8. gold.dim_health_category   (Dimension: General Health Self-Assessment)
--   9. gold.dim_loneliness_level  (Dimension: Loneliness Frequency)
--  10. gold.dim_isolation_level   (Dimension: Social Isolation Frequency)
--  11. gold.dim_ghq_severity      (Dimension: GHQ-12 Psychological Distress Bands)
--  12. gold.loneliness_trends_mart (Fact: Analysis-Ready Analytical Mart)
-- Compatible with: 001_initialize_warehouse.sql, Silver UKHLS pipeline
-- ============================================================================

SET NOCOUNT ON;

-- Ensure gold schema exists
IF SCHEMA_ID(N'gold') IS NULL
    EXEC(N'CREATE SCHEMA gold');
GO

-- ============================================================================
-- Teardown dependent objects first (Fact & Views before Dimensions)
-- Prevents Foreign Key reference constraint violation errors on re-run (Msg 3726)
-- ============================================================================
IF OBJECT_ID(N'gold.v_clustering_feature_matrix', N'V') IS NOT NULL DROP VIEW gold.v_clustering_feature_matrix;
IF OBJECT_ID(N'gold.v_association_rule_transactions', N'V') IS NOT NULL DROP VIEW gold.v_association_rule_transactions;
IF OBJECT_ID(N'gold.v_loneliness_demographic_summary', N'V') IS NOT NULL DROP VIEW gold.v_loneliness_demographic_summary;

IF OBJECT_ID(N'gold.loneliness_trends_mart', N'U') IS NOT NULL
    DROP TABLE gold.loneliness_trends_mart;
GO

-- ============================================================================
-- DIMENSION TABLES
-- Conformed lookup tables with human-readable labels and analytical groupings.
-- Design: Type 0 (Fixed) dimensions - UKHLS codebook values do not change.
-- ============================================================================

-- 1. Dimension: Sex
IF OBJECT_ID(N'gold.dim_sex', N'U') IS NOT NULL DROP TABLE gold.dim_sex;
GO
CREATE TABLE gold.dim_sex (
    sex_key     TINYINT NOT NULL PRIMARY KEY,
    sex_code    TINYINT NOT NULL,
    sex_label   VARCHAR(10) NOT NULL
);
INSERT INTO gold.dim_sex VALUES
    (0, 0, 'Unknown'),
    (1, 1, 'Male'),
    (2, 2, 'Female');
GO

-- 2. Dimension: Age Group (Project-specific analytical bands)
IF OBJECT_ID(N'gold.dim_age_group', N'U') IS NOT NULL DROP TABLE gold.dim_age_group;
GO
CREATE TABLE gold.dim_age_group (
    age_group_key   TINYINT NOT NULL PRIMARY KEY,
    age_min         INT NOT NULL,
    age_max         INT NOT NULL,
    age_band_label  VARCHAR(30) NOT NULL,
    life_stage      VARCHAR(30) NOT NULL
);
INSERT INTO gold.dim_age_group VALUES
    (1,  16, 24, '16-24',  'Young Adult'),
    (2,  25, 34, '25-34',  'Early Adult'),
    (3,  35, 44, '35-44',  'Mid Adult'),
    (4,  45, 54, '45-54',  'Late Adult'),
    (5,  55, 64, '55-64',  'Pre-Retirement'),
    (6,  65, 74, '65-74',  'Young Retiree'),
    (7,  75, 120,'75+',    'Elderly');
GO

-- 3. Dimension: UK Government Office Region
IF OBJECT_ID(N'gold.dim_region', N'U') IS NOT NULL DROP TABLE gold.dim_region;
GO
CREATE TABLE gold.dim_region (
    region_key      TINYINT NOT NULL PRIMARY KEY,
    region_code     INT NOT NULL,
    region_name     VARCHAR(30) NOT NULL,
    country         VARCHAR(15) NOT NULL
);
INSERT INTO gold.dim_region VALUES
    (0,  0, 'Unknown',            'Unknown'),
    (1,  1, 'North East',         'England'),
    (2,  2, 'North West',         'England'),
    (3,  3, 'Yorkshire & Humber', 'England'),
    (4,  4, 'East Midlands',      'England'),
    (5,  5, 'West Midlands',      'England'),
    (6,  6, 'East of England',    'England'),
    (7,  7, 'London',             'England'),
    (8,  8, 'South East',         'England'),
    (9,  9, 'South West',         'England'),
    (10, 10,'Wales',              'Wales'),
    (11, 11,'Scotland',           'Scotland'),
    (12, 12,'Northern Ireland',   'N. Ireland');
GO

-- 4. Dimension: Marital Status
IF OBJECT_ID(N'gold.dim_marital_status', N'U') IS NOT NULL DROP TABLE gold.dim_marital_status;
GO
CREATE TABLE gold.dim_marital_status (
    marital_key     TINYINT NOT NULL PRIMARY KEY,
    marital_code    INT NOT NULL,
    marital_label   VARCHAR(40) NOT NULL,
    is_partnered    BIT NOT NULL
);
INSERT INTO gold.dim_marital_status VALUES
    (0, 0, 'Unknown',                  0),
    (1, 1, 'Single (never married)',   0),
    (2, 2, 'Married / Civil Partner',  1),
    (3, 3, 'Separated',               0),
    (4, 4, 'Divorced / Dissolved CP',  0),
    (5, 5, 'Widowed / Surviving CP',   0),
    (6, 6, 'Living as Couple',         1);
GO

-- 5. Dimension: Ethnicity (ONS Harmonised 18-category)
IF OBJECT_ID(N'gold.dim_ethnicity', N'U') IS NOT NULL DROP TABLE gold.dim_ethnicity;
GO
CREATE TABLE gold.dim_ethnicity (
    ethnicity_key       TINYINT NOT NULL PRIMARY KEY,
    ethnicity_code      INT NOT NULL,
    ethnicity_label     VARCHAR(50) NOT NULL,
    ethnicity_broad     VARCHAR(30) NOT NULL
);
INSERT INTO gold.dim_ethnicity VALUES
    (0,  0,  'Unknown',                       'Unknown'),
    (1,  1,  'British/English/Scottish/Welsh', 'White'),
    (2,  2,  'Irish',                          'White'),
    (3,  3,  'Gypsy or Irish Traveller',       'White'),
    (4,  4,  'Other White',                    'White'),
    (5,  5,  'White and Black Caribbean',      'Mixed'),
    (6,  6,  'White and Black African',        'Mixed'),
    (7,  7,  'White and Asian',                'Mixed'),
    (8,  8,  'Other Mixed',                    'Mixed'),
    (9,  9,  'Indian',                         'Asian'),
    (10, 10, 'Pakistani',                      'Asian'),
    (11, 11, 'Bangladeshi',                    'Asian'),
    (12, 12, 'Chinese',                        'Asian'),
    (13, 13, 'Other Asian',                    'Asian'),
    (14, 14, 'Caribbean',                      'Black'),
    (15, 15, 'African',                        'Black'),
    (16, 16, 'Other Black',                    'Black'),
    (17, 17, 'Arab',                           'Other'),
    (97, 97, 'Other Ethnic Group',             'Other');
GO

-- 6. Dimension: Highest Qualification
IF OBJECT_ID(N'gold.dim_qualification', N'U') IS NOT NULL DROP TABLE gold.dim_qualification;
GO
CREATE TABLE gold.dim_qualification (
    qualification_key   TINYINT NOT NULL PRIMARY KEY,
    qualification_code  INT NOT NULL,
    qualification_label VARCHAR(50) NOT NULL,
    education_level     VARCHAR(20) NOT NULL
);
INSERT INTO gold.dim_qualification VALUES
    (0, 0, 'Unknown',                   'Unknown'),
    (1, 1, 'Degree',                    'Higher'),
    (2, 2, 'Other Higher Degree',       'Higher'),
    (3, 3, 'A Level / Equivalent',      'Secondary'),
    (4, 4, 'GCSE / Equivalent',         'Secondary'),
    (5, 5, 'Other Qualification',       'Other'),
    (9, 9, 'No Qualification',          'None');
GO

-- 7. Dimension: Employment Status
IF OBJECT_ID(N'gold.dim_employment', N'U') IS NOT NULL DROP TABLE gold.dim_employment;
GO
CREATE TABLE gold.dim_employment (
    employment_key      TINYINT NOT NULL PRIMARY KEY,
    employment_code     INT NOT NULL,
    employment_label    VARCHAR(50) NOT NULL,
    is_economically_active BIT NOT NULL
);
INSERT INTO gold.dim_employment VALUES
    (0,  0,  'Unknown',                        0),
    (1,  1,  'Self Employed',                  1),
    (2,  2,  'Paid Employment',                1),
    (3,  3,  'Unemployed',                     1),
    (4,  4,  'Retired',                        0),
    (5,  5,  'On Maternity Leave',             1),
    (6,  6,  'Family Care / Home',             0),
    (7,  7,  'Full-Time Student',              0),
    (8,  8,  'Long-Term Sick / Disabled',      0),
    (9,  9,  'On Government Training Scheme',  1),
    (10, 10, 'Unpaid Family Business',         1),
    (11, 11, 'On Apprenticeship',              1),
    (12, 12, 'Doing Something Else',           0),
    (13, 13, 'Waiting to Take Up Work',        1),
    (15, 15, 'On Furlough',                    1),
    (97, 97, 'Other',                          0);
GO

-- 8. Dimension: General Health Self-Assessment
IF OBJECT_ID(N'gold.dim_health_category', N'U') IS NOT NULL DROP TABLE gold.dim_health_category;
GO
CREATE TABLE gold.dim_health_category (
    health_key      TINYINT NOT NULL PRIMARY KEY,
    health_code     INT NOT NULL,
    health_label    VARCHAR(20) NOT NULL,
    health_broad    VARCHAR(15) NOT NULL
);
INSERT INTO gold.dim_health_category VALUES
    (0, 0, 'Unknown',    'Unknown'),
    (1, 1, 'Excellent',  'Good'),
    (2, 2, 'Good',       'Good'),
    (3, 3, 'Fair',       'Fair'),
    (4, 4, 'Poor',       'Poor'),
    (5, 5, 'Very Poor',  'Poor');
GO

-- 9. Dimension: Loneliness Frequency Level
IF OBJECT_ID(N'gold.dim_loneliness_level', N'U') IS NOT NULL DROP TABLE gold.dim_loneliness_level;
GO
CREATE TABLE gold.dim_loneliness_level (
    loneliness_key      TINYINT NOT NULL PRIMARY KEY,
    loneliness_code     INT NOT NULL,
    loneliness_label    VARCHAR(25) NOT NULL,
    is_lonely           BIT NOT NULL
);
INSERT INTO gold.dim_loneliness_level VALUES
    (0, 0, 'Unknown',            0),
    (1, 1, 'Hardly Ever/Never',  0),
    (2, 2, 'Some of the Time',   1),
    (3, 3, 'Often',              1);
GO

-- 10. Dimension: Social Isolation Frequency Level
IF OBJECT_ID(N'gold.dim_isolation_level', N'U') IS NOT NULL DROP TABLE gold.dim_isolation_level;
GO
CREATE TABLE gold.dim_isolation_level (
    isolation_key       TINYINT NOT NULL PRIMARY KEY,
    isolation_code      INT NOT NULL,
    isolation_label     VARCHAR(25) NOT NULL,
    is_isolated         BIT NOT NULL
);
INSERT INTO gold.dim_isolation_level VALUES
    (0, 0, 'Unknown',            0),
    (1, 1, 'Hardly Ever/Never',  0),
    (2, 2, 'Some of the Time',   1),
    (3, 3, 'Often',              1);
GO

-- 11. Dimension: GHQ-12 Psychological Distress Severity Bands
IF OBJECT_ID(N'gold.dim_ghq_severity', N'U') IS NOT NULL DROP TABLE gold.dim_ghq_severity;
GO
CREATE TABLE gold.dim_ghq_severity (
    ghq_severity_key    TINYINT NOT NULL PRIMARY KEY,
    caseness_min        INT NOT NULL,
    caseness_max        INT NOT NULL,
    severity_label      VARCHAR(30) NOT NULL,
    is_distressed       BIT NOT NULL
);
INSERT INTO gold.dim_ghq_severity VALUES
    (0, -1, -1, 'Unknown',                     0),
    (1,  0,  0, 'No Distress',                 0),
    (2,  1,  3, 'Low Distress',                0),
    (3,  4,  6, 'Moderate Distress (Caseness)', 1),
    (4,  7, 12, 'High Distress',               1);
GO

-- ============================================================================
-- FACT TABLE: gold.loneliness_trends_mart
-- Grain: One row per individual (pidp) per survey wave (wave_number = 15)
-- Purpose: Analysis-ready mart for Data Mining experiments:
--   - Loneliness & Isolation profiling
--   - Demographic breakdowns with conformed dimension keys
--   - GHQ-12 mental health bands
--   - Feature matrix for clustering (K-Means, hierarchical)
--   - Categorical fields for Association Rule Mining (Apriori/FP-Growth)
--   - Weighted statistical analysis
-- ============================================================================

IF OBJECT_ID(N'gold.loneliness_trends_mart', N'U') IS NOT NULL
    DROP TABLE gold.loneliness_trends_mart;
GO

CREATE TABLE gold.loneliness_trends_mart (
    -- ===== Grain Keys =====
    pidp                        BIGINT NOT NULL,
    wave_number                 TINYINT NOT NULL,

    -- ===== Dimension Foreign Keys =====
    sex_key                     TINYINT NOT NULL,
    age_group_key               TINYINT NOT NULL,
    region_key                  TINYINT NOT NULL,
    marital_key                 TINYINT NOT NULL,
    ethnicity_key               TINYINT NOT NULL,
    qualification_key           TINYINT NOT NULL,
    employment_key              TINYINT NOT NULL,
    health_key                  TINYINT NOT NULL,
    loneliness_key              TINYINT NOT NULL,
    isolation_key               TINYINT NOT NULL,
    ghq_severity_key            TINYINT NOT NULL,

    -- ===== Core Measures (Numeric for Clustering & Statistical Analysis) =====
    age                         INT NULL,
    birth_year                  INT NULL,
    net_monthly_income          DECIMAL(18,4) NULL,
    num_children                INT NULL,
    is_urban                    BIT NULL,
    is_full_time_job            BIT NULL,

    -- ===== Mental Health Measures =====
    general_health_score        INT NULL,          -- 1=Excellent..5=Very Poor (raw)
    ghq_likert_score            INT NULL,          -- GHQ-12 Likert 0-36 (higher = worse)
    ghq_caseness_score          INT NULL,          -- GHQ-12 Caseness 0-12 (>=4 = case)
    sf12_physical               DECIMAL(6,2) NULL, -- SF-12 Physical Component Summary
    sf12_mental                 DECIMAL(6,2) NULL, -- SF-12 Mental Component Summary

    -- ===== GHQ-12 Individual Items (12 Likert items for detailed analysis) =====
    ghq_concentration           INT NULL,
    ghq_sleep_loss              INT NULL,
    ghq_playing_useful_role     INT NULL,
    ghq_capable_decisions       INT NULL,
    ghq_constantly_strained     INT NULL,
    ghq_overcome_difficulties   INT NULL,
    ghq_enjoy_activities        INT NULL,
    ghq_face_up_problems        INT NULL,
    ghq_unhappy_depressed       INT NULL,
    ghq_losing_confidence       INT NULL,
    ghq_worthless               INT NULL,
    ghq_reasonably_happy        INT NULL,

    -- ===== Loneliness & Isolation (Raw + Categorical Labels) =====
    loneliness_score            INT NULL,          -- 1=Hardly ever, 2=Some, 3=Often
    loneliness_label            VARCHAR(25) NULL,
    isolation_score             INT NULL,          -- 1=Hardly ever, 2=Some, 3=Often
    isolation_label             VARCHAR(25) NULL,

    -- ===== Life Satisfaction Measures (1-7 Likert, lower = more satisfied) =====
    life_sat_health             INT NULL,
    life_sat_income             INT NULL,
    life_sat_housing            INT NULL,
    life_sat_leisure            INT NULL,
    life_sat_overall            INT NULL,
    life_sat_mean               DECIMAL(4,2) NULL, -- Engineered: Mean of available life_sat

    -- ===== Digital Engagement (Available proxy) =====
    social_with_kids            INT NULL,
    net_use_code                INT NULL,

    -- ===== Survey Weights (For population-representative analysis) =====
    weight_individual_lw        FLOAT NULL,
    weight_self_completion_lw   FLOAT NULL,
    weight_cross_sectional_xw   FLOAT NULL,

    -- ===== Engineered Binary Flags (For Association Rule Mining) =====
    flag_lonely                 BIT NOT NULL,      -- 1 if loneliness IN (2,3)
    flag_isolated               BIT NOT NULL,      -- 1 if isolation IN (2,3)
    flag_distressed             BIT NOT NULL,      -- 1 if ghq_caseness >= 4
    flag_poor_health            BIT NOT NULL,      -- 1 if general_health IN (4,5)
    flag_low_income             BIT NOT NULL,      -- 1 if income < 25th percentile
    flag_young_adult            BIT NOT NULL,      -- 1 if age 16-34
    flag_elderly                BIT NOT NULL,      -- 1 if age >= 65
    flag_lives_alone_proxy      BIT NOT NULL,      -- 1 if single AND num_children=0
    flag_economically_inactive  BIT NOT NULL,      -- 1 if not employed/self-employed

    -- ===== Data Warehouse Lineage =====
    _batch_id                   UNIQUEIDENTIFIER NOT NULL,
    _source_table               NVARCHAR(257) NOT NULL DEFAULT N'silver.ukhls_person_wave',
    _created_at                 DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),

    -- ===== Constraints =====
    CONSTRAINT PK_gold_loneliness_mart PRIMARY KEY (pidp, wave_number),

    CONSTRAINT FK_gold_mart_sex FOREIGN KEY (sex_key) REFERENCES gold.dim_sex(sex_key),
    CONSTRAINT FK_gold_mart_age_group FOREIGN KEY (age_group_key) REFERENCES gold.dim_age_group(age_group_key),
    CONSTRAINT FK_gold_mart_region FOREIGN KEY (region_key) REFERENCES gold.dim_region(region_key),
    CONSTRAINT FK_gold_mart_marital FOREIGN KEY (marital_key) REFERENCES gold.dim_marital_status(marital_key),
    CONSTRAINT FK_gold_mart_ethnicity FOREIGN KEY (ethnicity_key) REFERENCES gold.dim_ethnicity(ethnicity_key),
    CONSTRAINT FK_gold_mart_qualification FOREIGN KEY (qualification_key) REFERENCES gold.dim_qualification(qualification_key),
    CONSTRAINT FK_gold_mart_employment FOREIGN KEY (employment_key) REFERENCES gold.dim_employment(employment_key),
    CONSTRAINT FK_gold_mart_health FOREIGN KEY (health_key) REFERENCES gold.dim_health_category(health_key),
    CONSTRAINT FK_gold_mart_loneliness FOREIGN KEY (loneliness_key) REFERENCES gold.dim_loneliness_level(loneliness_key),
    CONSTRAINT FK_gold_mart_isolation FOREIGN KEY (isolation_key) REFERENCES gold.dim_isolation_level(isolation_key),
    CONSTRAINT FK_gold_mart_ghq FOREIGN KEY (ghq_severity_key) REFERENCES gold.dim_ghq_severity(ghq_severity_key)
);
GO

-- ===== Analytical Indexes =====
-- Optimized for common research queries and Data Mining feature selection
CREATE NONCLUSTERED INDEX IX_gold_mart_loneliness_profile
ON gold.loneliness_trends_mart (loneliness_key, isolation_key, ghq_severity_key)
INCLUDE (age, sex_key, region_key, weight_self_completion_lw);

CREATE NONCLUSTERED INDEX IX_gold_mart_demographic_slice
ON gold.loneliness_trends_mart (sex_key, age_group_key, region_key)
INCLUDE (loneliness_score, isolation_score, ghq_caseness_score, weight_individual_lw);

CREATE NONCLUSTERED INDEX IX_gold_mart_flags_arm
ON gold.loneliness_trends_mart (flag_lonely, flag_isolated, flag_distressed, flag_poor_health)
INCLUDE (flag_low_income, flag_young_adult, flag_elderly);
GO

PRINT '===================================================';
PRINT 'Gold Layer: 11 Dimension Tables + loneliness_trends_mart created.';
PRINT '===================================================';
GO
