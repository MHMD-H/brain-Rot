

USE [main-db];
GO

-- Create Gold schema if not exists
IF SCHEMA_ID(N'gold') IS NULL EXEC(N'CREATE SCHEMA gold');
GO

-- ============================================================================
-- 1. EUROBAROMETER FL579 YOUTHS STAR SCHEMA
-- ============================================================================

-- Dimension: Youths Participants Profile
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

-- Fact Table: Youths Survey Responses & Weights
IF OBJECT_ID(N'gold.fact_eb_youths_survey', N'U') IS NULL
CREATE TABLE gold.fact_eb_youths_survey (
    fact_id BIGINT IDENTITY(1,1) PRIMARY KEY,
    participant_key BIGINT NOT NULL,
    participant_id NVARCHAR(255) NOT NULL,
    weight_w1 DECIMAL(20,16),
    weight_w87 DECIMAL(20,16),
    weight_w5 DECIMAL(20,16),
    weight_w6 DECIMAL(20,16),
    CONSTRAINT FK_fact_eb_youths_participant FOREIGN KEY (participant_key) 
        REFERENCES gold.dim_eb_youths_participants(participant_key)
);
GO

-- ============================================================================
-- 2. EUROBAROMETER FL579 PARENTS STAR SCHEMA
-- ============================================================================

-- Dimension: Parents Participants Profile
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

-- Fact Table: Parents Survey Responses & Weights
IF OBJECT_ID(N'gold.fact_eb_parents_survey', N'U') IS NULL
CREATE TABLE gold.fact_eb_parents_survey (
    fact_id BIGINT IDENTITY(1,1) PRIMARY KEY,
    participant_key BIGINT NOT NULL,
    participant_id NVARCHAR(255) NOT NULL,
    weight_w1 DECIMAL(20,16),
    weight_w87 DECIMAL(20,16),
    weight_w5 DECIMAL(20,16),
    weight_w6 DECIMAL(20,16),
    CONSTRAINT FK_fact_eb_parents_participant FOREIGN KEY (participant_key) 
        REFERENCES gold.dim_eb_parents_participants(participant_key)
);
GO

PRINT 'Flash Eurobarometer 579 Gold Star Schema created successfully with PKs and FKs!';
GO

-- The source response is the declared fact grain. Reject accidental duplicates.
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'gold.fact_eb_youths_survey') AND name=N'UX_gold_eb_youth_response')
    CREATE UNIQUE INDEX UX_gold_eb_youth_response ON gold.fact_eb_youths_survey(participant_id);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'gold.fact_eb_parents_survey') AND name=N'UX_gold_eb_parent_response')
    CREATE UNIQUE INDEX UX_gold_eb_parent_response ON gold.fact_eb_parents_survey(participant_id);
GO
