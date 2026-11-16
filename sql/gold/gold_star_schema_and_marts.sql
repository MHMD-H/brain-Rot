

USE dm_project_dw;
GO

-- Create Gold schema if not exists
IF SCHEMA_ID(N'gold') IS NULL EXEC(N'CREATE SCHEMA gold');
GO

-- ----------------------------------------------------------------------------
-- 1. UKHLS Gold Star Schema
-- ----------------------------------------------------------------------------

-- Dimension: Demographics & Profile (UKHLS)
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

-- Fact Table: Wave 15 Health, Loneliness & Social Media Observations (UKHLS)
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
    CONSTRAINT FK_fact_ukhls_participant FOREIGN KEY (participant_key) REFERENCES gold.dim_ukhls_participants(participant_key)
);
GO

-- ----------------------------------------------------------------------------
-- 2. Eurobarometer FL579 Gold Star Schema (Youths Sample)
-- ----------------------------------------------------------------------------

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

IF OBJECT_ID(N'gold.fact_eb_youths_survey', N'U') IS NULL
CREATE TABLE gold.fact_eb_youths_survey (
    fact_id BIGINT IDENTITY(1,1) PRIMARY KEY,
    participant_key BIGINT NOT NULL,
    participant_id NVARCHAR(255) NOT NULL,
    weight_w1 DECIMAL(20,16),
    weight_w87 DECIMAL(20,16),
    CONSTRAINT FK_fact_eb_youths FOREIGN KEY (participant_key) REFERENCES gold.dim_eb_youths_participants(participant_key)
);
GO

-- ----------------------------------------------------------------------------
-- 3. Aggregated Cross-Study Comparison View (Per proposal requirements)
-- ----------------------------------------------------------------------------
CREATE OR ALTER VIEW gold.vw_cross_study_summary AS
SELECT 
    'UKHLS Wave 15' AS study_name,
    CAST(sex_label AS VARCHAR(50)) AS demographic_group,
    COUNT(p.pidp) AS total_participants,
    AVG(CAST(f.loneliness AS FLOAT)) AS avg_loneliness_score,
    AVG(CAST(f.net_use AS FLOAT)) AS avg_net_use_score
FROM gold.fact_ukhls_wave15 f
JOIN gold.dim_ukhls_participants p ON f.participant_key = p.participant_key
GROUP BY sex_label

UNION ALL

SELECT 
    'Eurobarometer FL579 Youths' AS study_name,
    CAST(country_label AS VARCHAR(50)) AS demographic_group,
    COUNT(participant_id) AS total_participants,
    NULL AS avg_loneliness_score,
    NULL AS avg_net_use_score
FROM gold.dim_eb_youths_participants
GROUP BY country_label;
GO

PRINT 'Gold Layer Star Schema and Analytical Views created successfully!';
GO