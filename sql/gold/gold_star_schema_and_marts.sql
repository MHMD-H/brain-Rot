-- ============================================================================
-- Script: 01_gold_star_schema_and_marts.sql
-- Project: Brain Rot Data Warehouse
-- Phase: 3 - Gold Layer (Full Star Schema with PKs, FKs & Dimensions)
-- ============================================================================

USE dm_project_dw;
GO

-- Create Gold schema if not exists
IF SCHEMA_ID(N'gold') IS NULL EXEC(N'CREATE SCHEMA gold');
GO

-- ============================================================================
-- 1. UKHLS WAVE 15 STAR SCHEMA
-- ============================================================================

-- Dimension: Participants Demographic Profile
IF OBJECT_ID(N'gold.dim_ukhls_participants', N'U') IS NULL
CREATE TABLE gold.dim_ukhls_participants (
    participant_key BIGINT IDENTITY(1,1) PRIMARY KEY,
    pidp BIGINT NOT NULL,
    sex_label VARCHAR(20),
    age_group_13 INT,
    urban_rural INT,
    government_office_region INT,
    CONSTRAINT UK_gold_ukhls_pidp UNIQUE (pidp)
);
GO

-- Fact Table: Wave 15 Observations & Health/Screen Metrics
IF OBJECT_ID(N'gold.fact_ukhls_wave15', N'U') IS NULL
CREATE TABLE gold.fact_ukhls_wave15 (
    fact_id BIGINT IDENTITY(1,1) PRIMARY KEY,
    participant_key BIGINT NOT NULL,
    pidp BIGINT NOT NULL,
    wave_number INT NOT NULL,
    age_dv INT,
    general_health INT,
    sf12_physical_component DECIMAL(6,2),
    sf12_mental_component DECIMAL(6,2),
    ghq_score_likert INT,
    ghq_score_caseness INT,
    loneliness INT,
    social_isolation INT,
    life_sat_overall INT,
    net_use INT,
    weight_indscus_lw FLOAT,
    CONSTRAINT FK_fact_ukhls_participant FOREIGN KEY (participant_key) 
        REFERENCES gold.dim_ukhls_participants(participant_key)
);
GO

-- ============================================================================
-- 2. EUROBAROMETER FL579 YOUTHS STAR SCHEMA
-- ============================================================================

-- Dimension: Youth Participant Profile & Attributes
IF OBJECT_ID(N'gold.dim_eb_youths_participants', N'U') IS NULL
CREATE TABLE gold.dim_eb_youths_participants (
    participant_key BIGINT IDENTITY(1,1) PRIMARY KEY,
    participant_id NVARCHAR(255) NOT NULL,
    iso_country_code NVARCHAR(255),
    country_label NVARCHAR(255),
    interview_language NVARCHAR(255),
    CONSTRAINT UK_gold_eb_youths_pid UNIQUE (participant_id)
);
GO

-- Fact Table: Youth Survey Responses & Weights
IF OBJECT_ID(N'gold.fact_eb_youths_survey', N'U') IS NULL
CREATE TABLE gold.fact_eb_youths_survey (
    fact_id BIGINT IDENTITY(1,1) PRIMARY KEY,
    participant_key BIGINT NOT NULL,
    participant_id NVARCHAR(255) NOT NULL,
    weight_w1 DECIMAL(20,16),
    weight_w87 DECIMAL(20,16),
    CONSTRAINT FK_fact_eb_youths_participant FOREIGN KEY (participant_key) 
        REFERENCES gold.dim_eb_youths_participants(participant_key)
);
GO

-- ============================================================================
-- 3. EUROBAROMETER FL579 PARENTS STAR SCHEMA
-- ============================================================================

-- Dimension: Parent Participant Profile
IF OBJECT_ID(N'gold.dim_eb_parents_participants', N'U') IS NULL
CREATE TABLE gold.dim_eb_parents_participants (
    participant_key BIGINT IDENTITY(1,1) PRIMARY KEY,
    participant_id NVARCHAR(255) NOT NULL,
    iso_country_code NVARCHAR(255),
    country_label NVARCHAR(255),
    interview_language NVARCHAR(255),
    CONSTRAINT UK_gold_eb_parents_pid UNIQUE (participant_id)
);
GO

-- Fact Table: Parent Survey Responses & Weights
IF OBJECT_ID(N'gold.fact_eb_parents_survey', N'U') IS NULL
CREATE TABLE gold.fact_eb_parents_survey (
    fact_id BIGINT IDENTITY(1,1) PRIMARY KEY,
    participant_key BIGINT NOT NULL,
    participant_id NVARCHAR(255) NOT NULL,
    weight_w1 DECIMAL(20,16),
    weight_w87 DECIMAL(20,16),
    CONSTRAINT FK_fact_eb_parents_participant FOREIGN KEY (participant_key) 
        REFERENCES gold.dim_eb_parents_participants(participant_key)
);
GO

PRINT 'Full Gold Star Schema with Dimensions, Facts, PKs and FKs created successfully!';
GO