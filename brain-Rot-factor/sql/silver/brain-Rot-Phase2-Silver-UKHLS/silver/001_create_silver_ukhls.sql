USE [main-db];
GO

-- ============================================================================
-- Script: 001_create_silver_ukhls.sql
-- Project: Brain Rot Data Warehouse
-- Phase: 2 - Silver Layer (UKHLS Dataset)
-- Source: Understanding Society Wave 15 (o_indresp)
-- Target Tables:
--   1. silver.ukhls_person_wave (Cleaned person-by-wave longitudinal representation)
--   2. silver.ukhls_rejected_records (Explicit rejected row tracking with reasons)
-- Compatible with: 001_initialize_warehouse.sql
-- ============================================================================

SET NOCOUNT ON;

-- Ensure silver schema exists
IF SCHEMA_ID(N'silver') IS NULL
    EXEC(N'CREATE SCHEMA silver');
GO

-- Drop existing tables if re-deploying
IF OBJECT_ID(N'silver.ukhls_person_wave', N'U') IS NOT NULL
    DROP TABLE silver.ukhls_person_wave;
GO

IF OBJECT_ID(N'silver.ukhls_rejected_records', N'U') IS NOT NULL
    DROP TABLE silver.ukhls_rejected_records;
GO

-- ============================================================================
-- 1. Rejected Records Table
-- Requirement: "Record rejected rows with a reason instead of silently deleting them."
-- ============================================================================
CREATE TABLE silver.ukhls_rejected_records
(
    rejection_id        BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    batch_id            UNIQUEIDENTIFIER NOT NULL,
    pidp_raw            VARCHAR(50) NULL,
    rejection_reason    NVARCHAR(500) NOT NULL,
    raw_data_sample     NVARCHAR(2000) NULL,
    rejected_at         DATETIME2(3) NOT NULL CONSTRAINT DF_ukhls_rejected_at DEFAULT SYSUTCDATETIME()
);
GO

-- ============================================================================
-- 2. Silver UKHLS Person-by-Wave Cleaned Representation Table
-- Requirement: "Build a clear person-by-wave representation using the correct longitudinal identifier."
-- Grain: One record per individual participant per survey wave (pidp + wave_number)
-- ============================================================================
CREATE TABLE silver.ukhls_person_wave
(
    -- ------------------------------------------------------------------------
    -- Longitudinal & Wave Identification (UKHLS Core Keys)
    -- ------------------------------------------------------------------------
    pidp                        BIGINT NOT NULL,                    -- Longitudinal individual identifier (cross-wave key)
    wave_number                 TINYINT NOT NULL,                   -- Survey wave number (15 for Wave O)
    wave_code                   CHAR(1) NOT NULL,                   -- Survey wave letter prefix ('o')
    hidp                        BIGINT NULL,                        -- Household identifier in current wave
    pno                         INT NULL,                           -- Person number within household

    -- ------------------------------------------------------------------------
    -- Survey Fieldwork & Administrative Metadata
    -- ------------------------------------------------------------------------
    interview_month             INT NULL,                           -- Month of interview (1-12)
    interview_quarter           INT NULL,                           -- Quarter of interview (1-4)
    interview_outcome           INT NULL,                           -- Fieldwork outcome code (11=Full interview, 13=Partial, 21=Proxy)
    sampling_status             INT NULL,                           -- Sample status indicator
    household_origin            INT NULL,                           -- Household sample origin code
    member_origin               INT NULL,                           -- Individual sample origin code
    psu                         BIGINT NULL,                        -- Primary Sampling Unit (for complex survey variance)
    strata                      BIGINT NULL,                        -- Sampling stratum (for complex survey variance)

    -- ------------------------------------------------------------------------
    -- Demographics (Cleaned, Typed, Negative Codes mapped to NULL)
    -- ------------------------------------------------------------------------
    age_dv                      INT NULL,                           -- Derived age at interview
    dvage_enumerated            INT NULL,                           -- Enumerated age from household grid
    age_group_13                INT NULL,                           -- Derived 13-category age grouping
    birth_year                  INT NULL,                           -- 4-digit calendar year of birth
    sex                         TINYINT NULL,                       -- Biological sex: 1=Male, 2=Female
    sex_label                   VARCHAR(10) NULL,                   -- Harmonized label: 'Male', 'Female', 'Unknown'
    marital_status              INT NULL,                           -- Derived de facto marital status
    ethnicity                   INT NULL,                           -- Derived ethnic group (harmonized)
    highest_qualification       INT NULL,                           -- Derived highest educational qualification
    employment_status           INT NULL,                           -- Economic activity status (o_jbstat)
    job_full_time               INT NULL,                           -- Full-time (1) / Part-time (2) work status
    net_monthly_income          DECIMAL(18, 4) NULL,                -- Net personal monthly income in GBP (o_fimnnet_dv)
    government_office_region    INT NULL,                           -- UK Government Office Region
    urban_rural                 INT NULL,                           -- Urban (1) vs Rural (2) settlement indicator
    num_children                INT NULL,                           -- Number of dependent children in household

    -- ------------------------------------------------------------------------
    -- General Health & Physical/Mental Health Dimensions
    -- ------------------------------------------------------------------------
    general_health              INT NULL,                           -- Self-rated health: 1=Excellent .. 5=Poor
    sf12_physical_component     DECIMAL(6, 2) NULL,                 -- SF-12 Physical Component Summary (PCS)
    sf12_mental_component       DECIMAL(6, 2) NULL,                 -- SF-12 Mental Component Summary (MCS)
    ghq_score_likert            INT NULL,                           -- GHQ-12 total score (Likert scoring: 0 to 36)
    ghq_score_caseness          INT NULL,                           -- GHQ-12 total score (Caseness scoring: 0 to 12)

    -- ------------------------------------------------------------------------
    -- General Health Questionnaire (GHQ-12) Individual Items (1 to 4)
    -- ------------------------------------------------------------------------
    ghq_concentration           INT NULL,                           -- o_scghqa: able to concentrate
    ghq_sleep_loss              INT NULL,                           -- o_scghqb: lost sleep over worry
    ghq_playing_useful_role     INT NULL,                           -- o_scghqc: playing a useful part
    ghq_capable_decisions       INT NULL,                           -- o_scghqd: capable of making decisions
    ghq_constantly_strained     INT NULL,                           -- o_scghqe: felt constantly under strain
    ghq_overcome_difficulties   INT NULL,                           -- o_scghqf: couldn't overcome difficulties
    ghq_enjoy_activities        INT NULL,                           -- o_scghqg: enjoy day-to-day activities
    ghq_face_up_problems        INT NULL,                           -- o_scghqh: able to face up to problems
    ghq_unhappy_depressed       INT NULL,                           -- o_scghqi: feeling unhappy or depressed
    ghq_losing_confidence       INT NULL,                           -- o_scghqj: losing confidence in self
    ghq_worthless               INT NULL,                           -- o_scghqk: thinking of self as worthless
    ghq_reasonably_happy        INT NULL,                           -- o_scghql: reasonably happy, all things considered

    -- ------------------------------------------------------------------------
    -- Loneliness & Social Isolation (Core Brain-Rot Experiment Variables)
    -- ------------------------------------------------------------------------
    loneliness                  INT NULL,                           -- o_sclonely: 1=Hardly ever/never, 2=Some of the time, 3=Often
    loneliness_label            VARCHAR(30) NULL,                   -- Standardized label
    social_isolation            INT NULL,                           -- o_scisolate: 1=Hardly ever/never, 2=Some of the time, 3=Often
    social_isolation_label      VARCHAR(30) NULL,                   -- Standardized label
    life_sat_health             INT NULL,                           -- o_sclfsat1: 1 (completely dissatisfied) to 7 (completely satisfied)
    life_sat_income             INT NULL,                           -- o_sclfsat2: 1 to 7
    life_sat_housing            INT NULL,                           -- o_sclfsat3: 1 to 7
    life_sat_leisure            INT NULL,                           -- o_sclfsat7: 1 to 7
    life_sat_overall            INT NULL,                           -- o_sclfsato: 1 to 7
    social_with_kids            INT NULL,                           -- o_socialkid: social interaction with children

    -- ------------------------------------------------------------------------
    -- Digital & Internet Measures
    -- ------------------------------------------------------------------------
    net_use                     INT NULL,                           -- o_netuse: frequency of personal internet use

    -- ------------------------------------------------------------------------
    -- Survey Weights (Essential for design-based variance & attrition correction)
    -- ------------------------------------------------------------------------
    weight_indinus_lw           FLOAT NULL,                         -- Longitudinal individual weight (UK/GB sample)
    weight_indscus_lw           FLOAT NULL,                         -- Longitudinal self-completion weight (UK/GB sample)
    weight_indinub_lw           FLOAT NULL,                         -- Longitudinal individual weight (UKHLS + BHPS sample)
    weight_indscub_lw           FLOAT NULL,                         -- Longitudinal self-completion weight (UKHLS + BHPS sample)
    weight_ind5mus_lw           FLOAT NULL,                         -- Longitudinal 5-main UK samples weight
    weight_ind5mus_xw           FLOAT NULL,                         -- Cross-sectional individual weight

    -- ------------------------------------------------------------------------
    -- Data Warehouse Lineage & Auditing Metadata
    -- ------------------------------------------------------------------------
    _batch_id                   UNIQUEIDENTIFIER NOT NULL,
    _source_table               NVARCHAR(257) NOT NULL CONSTRAINT DF_ukhls_silver_src DEFAULT N'bronze.uk_indresp_raw',
    _created_at                 DATETIME2(3) NOT NULL CONSTRAINT DF_ukhls_silver_dt DEFAULT SYSUTCDATETIME(),

    -- ------------------------------------------------------------------------
    -- Primary Key Constraint
    -- Enforces longitudinal grain: exactly one row per participant per wave
    -- ------------------------------------------------------------------------
    CONSTRAINT PK_silver_ukhls_person_wave PRIMARY KEY (pidp, wave_number),

    -- ------------------------------------------------------------------------
    -- Domain Integrity & Range Constraints
    -- ------------------------------------------------------------------------
    CONSTRAINT CK_silver_ukhls_wave CHECK (wave_number = 15 AND wave_code = 'o'),
    CONSTRAINT CK_silver_ukhls_age CHECK (age_dv IS NULL OR (age_dv >= 0 AND age_dv <= 120)),
    CONSTRAINT CK_silver_ukhls_sex CHECK (sex IS NULL OR sex IN (1, 2)),
    CONSTRAINT CK_silver_ukhls_loneliness CHECK (loneliness IS NULL OR loneliness IN (1, 2, 3)),
    CONSTRAINT CK_silver_ukhls_isolation CHECK (social_isolation IS NULL OR social_isolation IN (1, 2, 3)),
    CONSTRAINT CK_silver_ukhls_ghq1 CHECK (ghq_score_likert IS NULL OR (ghq_score_likert >= 0 AND ghq_score_likert <= 36)),
    CONSTRAINT CK_silver_ukhls_ghq2 CHECK (ghq_score_caseness IS NULL OR (ghq_score_caseness >= 0 AND ghq_score_caseness <= 12)),
    CONSTRAINT CK_silver_ukhls_general_health CHECK (general_health IS NULL OR (general_health >= 1 AND general_health <= 5)),
    CONSTRAINT CK_silver_ukhls_lfsato CHECK (life_sat_overall IS NULL OR (life_sat_overall >= 1 AND life_sat_overall <= 7))
);
GO

-- Analytical Index for Project Research (Loneliness and Demographic breakdowns)
CREATE NONCLUSTERED INDEX IX_silver_ukhls_loneliness_age
ON silver.ukhls_person_wave (loneliness, age_dv)
INCLUDE (sex, general_health, ghq_score_likert, weight_indscus_lw);
GO

PRINT 'Successfully created silver.ukhls_person_wave and silver.ukhls_rejected_records.';
GO
