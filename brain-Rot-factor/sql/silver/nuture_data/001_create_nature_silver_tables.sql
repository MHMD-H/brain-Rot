/* =========================================================================
   Silver Layer - Step 1: Rule Table, Audit Tables & Silver Domain Tables
   Dataset: Nature Cognitive Dataset
   Database: [brain rot]
   Save Path: C:\Users\ENG_AHMED\source\repos\MHMD-H\brain-Rot\sql\silver\001_create_nature_silver_tables.sql
   ========================================================================= */
USE [main-db];
GO

IF SCHEMA_ID(N'silver') IS NULL
    EXEC(N'CREATE SCHEMA silver');
GO

/* =========================================================================
   1. Rule Table: Defects Observed in Bronze, Transformation Rules & Policies
   ========================================================================= */
DROP TABLE IF EXISTS silver.nature_cleaning_rules;
GO

CREATE TABLE silver.nature_cleaning_rules (
    rule_id                  INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    source_bronze_table      NVARCHAR(128) NOT NULL,
    target_silver_table      NVARCHAR(128) NOT NULL,
    column_or_metric_name    NVARCHAR(128) NOT NULL,
    observed_bronze_defect   NVARCHAR(500) NOT NULL,
    transformation_rule      NVARCHAR(500) NOT NULL,
    invalid_or_missing_rule  NVARCHAR(500) NOT NULL
);
GO

INSERT INTO silver.nature_cleaning_rules (
    source_bronze_table, target_silver_table, column_or_metric_name,
    observed_bronze_defect, transformation_rule, invalid_or_missing_rule
)
VALUES
(N'bronze.nature_q_raw', N'silver.nature_participant_questionnaire', N'folder_id & subscales',
 N'Stored as raw VARCHAR(50); needs linking key and task completion flags across tasks.',
 N'Cast folder_id to INT PK, trim interrupt_group, cast 8 questionnaire subscales to DECIMAL(10,4).',
 N'Reject row to silver.nature_rejected_rows if folder_id is NULL, non-numeric, or outside [0, 200] subscale bounds.'),

(N'bronze.nature_q_raw', N'silver.nature_participant_questionnaire', N'Derived: meta_total_score & completion_status',
 N'No pre-computed total metacognition score or cross-task completion indicator in Bronze.',
 N'Calculate meta_total_score = META_CC + META_POS + META_CSC + META_NEG + META_NC; flag completed_ld_task, completed_pm_task, tasks_completed_count, and completion_status (COMPLETED_ALL_TASKS vs COMPLETED_ONE_TASK).',
 N'If any subscale is NULL, meta_total_score defaults to NULL without inventing values.'),

(N'bronze.nature_acc_raw + bronze.nature_ddm_raw', N'silver.nature_task_results', N'folder_id, task, measure, accuracy, DDM params',
 N'Stored in two separate raw VARCHAR tables with different column orders (task vs interrupt).',
 N'Join acc and ddm 1-to-1 on (folder_id, task, measure) and link to questionnaire strictly via folder_id; cast accuracy and DDM parameters to DECIMAL(12,6).',
 N'Reject orphan participants not in nature_q_raw or accuracy outside [0.0, 1.0] to silver.nature_rejected_rows.'),

(N'bronze.nature_acc_raw + bronze.nature_ddm_raw', N'silver.nature_task_results', N'Derived: error_rate & caution_efficiency_ratio',
 N'Derived task performance metrics are not materialized in raw files.',
 N'Calculate error_rate = 1.0 - accuracy, and caution_efficiency_ratio = drift / NULLIF(bound, 0).',
 N'If bound <= 0, caution_efficiency_ratio is set to NULL.'),

(N'bronze.nature_rt_raw', N'silver.nature_trial_records', N'rt, success, correct & duplicate trial pair',
 N'103 blank rt values when success = False (timeout); 1 exact duplicate row combination (folder_id=110, PM, rest, post, BLAU, rt=0.8054114).',
 N'Preserve trial-level grain; cast success/correct to BIT; cast rt to DECIMAL(12,6); calculate derived rt_milliseconds = rt * 1000.0; flag timeout trials with is_timeout_missing_rt = 1.',
 N'Keep 103 timeout rows with rt_seconds = NULL and is_timeout_missing_rt = 1; route the 1 exact duplicate row and any non-timeout blank/negative rt to silver.nature_rejected_rows with reason.'),

(N'bronze.nature_mendeley_raw', N'silver.nature_mendeley_survey', N'ID, Age, VideoGames',
 N'Mixed ID formats (142 numeric, 179 Qualtrics R_*); 1 blank Age (ID=R_4NvnfR); 2 blank VideoGames (ID=16832, 16885); column [Social media] has space.',
 N'Keep Mendeley cohort separate from folder_id study; classify id_format_type; rename [Social media] to social_media_hours; cast numbers safely; calculate derived crt_reflective_score = 3 - CRT_Intuitive and total_daily_media_hours.',
 N'Retain legitimate survey item non-response (Age, VideoGames) as NULL with explicit missingness flags (is_age_missing, is_videogames_missing).'),

(N'bronze.nature_mendeley_raw', N'silver.nature_mendeley_survey', N'RSPAN & N_TLX_Av domain anomalies',
 N'1 row has RSPAN = 1.34 (> 1.0 theoretical max at ID=16570); 14 rows have N_TLX_Av > 100.0 (unweighted raw sum scale).',
 N'Validate RSPAN within [0.0, 1.0] and N_TLX_Av within [0.0, 100.0].',
 N'Route out-of-range domain rows (RSPAN > 1.0 or N_TLX_Av > 100.0) to silver.nature_rejected_rows with explicit domain violation reason so no invalid metric enters Gold.');
GO

/* =========================================================================
   2. Governance Tables: Rejected Rows Quarantine & Transformation Audit Log
   ========================================================================= */
DROP TABLE IF EXISTS silver.nature_rejected_rows;
GO

CREATE TABLE silver.nature_rejected_rows (
    rejection_id       BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    batch_id           UNIQUEIDENTIFIER NOT NULL,
    source_table       NVARCHAR(128) NOT NULL,
    target_table       NVARCHAR(128) NOT NULL,
    record_identifier  NVARCHAR(255) NOT NULL,
    rejection_category VARCHAR(50) NOT NULL,
    rejection_reason   NVARCHAR(500) NOT NULL,
    raw_row_summary    NVARCHAR(2000) NULL,
    rejected_at        DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

DROP TABLE IF EXISTS silver.nature_transformation_log;
GO

CREATE TABLE silver.nature_transformation_log (
    transform_id            BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    batch_id                UNIQUEIDENTIFIER NOT NULL,
    source_name             NVARCHAR(100) NOT NULL,
    source_table            NVARCHAR(128) NOT NULL,
    target_table            NVARCHAR(128) NOT NULL,
    started_at              DATETIME2(3) NOT NULL,
    finished_at             DATETIME2(3) NULL,
    bronze_rows_read        BIGINT NOT NULL,
    silver_rows_accepted    BIGINT NOT NULL,
    rows_rejected           BIGINT NOT NULL,
    duplicate_rows_removed  BIGINT NOT NULL,
    reconciliation_status   VARCHAR(30) NOT NULL,
    status                  VARCHAR(30) NOT NULL,
    message                 NVARCHAR(4000) NULL
);
GO

/* =========================================================================
   3. Silver Domain Tables for Nature Cognitive Dataset
   ========================================================================= */
DROP TABLE IF EXISTS silver.nature_trial_records;
DROP TABLE IF EXISTS silver.nature_task_results;
DROP TABLE IF EXISTS silver.nature_participant_questionnaire;
DROP TABLE IF EXISTS silver.nature_mendeley_survey;
GO

/* 3.1 Experimental Cohort Table 1: Participant Questionnaire & Task Completion Summary */
CREATE TABLE silver.nature_participant_questionnaire (
    folder_id              INT NOT NULL PRIMARY KEY,
    interrupt_group        VARCHAR(20) NOT NULL,
    suq_score              DECIMAL(10,4) NULL,
    bsmars_score           DECIMAL(10,4) NULL,
    meta_cc_score          DECIMAL(10,4) NULL,
    meta_pos_score         DECIMAL(10,4) NULL,
    meta_csc_score         DECIMAL(10,4) NULL,
    meta_neg_score         DECIMAL(10,4) NULL,
    meta_nc_score          DECIMAL(10,4) NULL,
    engage_score           DECIMAL(10,4) NULL,
    meta_total_score       DECIMAL(10,4) NULL,
    ld_accuracy_delta      DECIMAL(10,6) NULL,
    pm_accuracy_delta      DECIMAL(10,6) NULL,
    completed_ld_task      BIT NOT NULL,
    completed_pm_task      BIT NOT NULL,
    tasks_completed_count  INT NOT NULL,
    completion_status      VARCHAR(30) NOT NULL,
    loaded_at              DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

/* 3.2 Experimental Cohort Table 2: Unified Task Accuracy & DDM Results */
CREATE TABLE silver.nature_task_results (
    folder_id                INT NOT NULL,
    task                     VARCHAR(10) NOT NULL,
    measure                  VARCHAR(10) NOT NULL,
    interrupt_group          VARCHAR(20) NOT NULL,
    accuracy                 DECIMAL(10,6) NOT NULL,
    error_rate               DECIMAL(10,6) NOT NULL,
    drift_rate               DECIMAL(12,6) NOT NULL,
    diffusion_noise          DECIMAL(12,6) NOT NULL,
    decision_bound           DECIMAL(12,6) NOT NULL,
    non_decision_time_sec    DECIMAL(12,6) NOT NULL,
    caution_efficiency_ratio DECIMAL(12,6) NULL,
    loaded_at                DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT PK_silver_nature_task_results PRIMARY KEY (folder_id, task, measure),
    CONSTRAINT FK_silver_task_participant FOREIGN KEY (folder_id)
        REFERENCES silver.nature_participant_questionnaire(folder_id)
);
GO

/* 3.3 Experimental Cohort Table 3: Trial-Level Reaction Time Records */
CREATE TABLE silver.nature_trial_records (
    trial_silver_id          BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    folder_id                INT NOT NULL,
    task                     VARCHAR(10) NOT NULL,
    interrupt_group          VARCHAR(20) NOT NULL,
    measure                  VARCHAR(10) NOT NULL,
    trial_number_in_phase    INT NOT NULL,
    stimulus                 NVARCHAR(255) NOT NULL,
    is_response_recorded     BIT NOT NULL,
    is_correct               BIT NOT NULL,
    is_timeout_missing_rt    BIT NOT NULL,
    rt_seconds               DECIMAL(12,6) NULL,
    rt_milliseconds          DECIMAL(12,3) NULL,
    loaded_at                DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT FK_silver_trial_participant FOREIGN KEY (folder_id)
        REFERENCES silver.nature_participant_questionnaire(folder_id)
);
GO

/* 3.4 Independent Mendeley Cohort Table: Media Multitasking & Cognitive Survey */
CREATE TABLE silver.nature_mendeley_survey (
    participant_id           VARCHAR(50) NOT NULL PRIMARY KEY,
    id_format_type           VARCHAR(20) NOT NULL,
    age_years                INT NULL,
    is_age_missing           BIT NOT NULL,
    gender_code              INT NOT NULL,
    gender_label             VARCHAR(20) NOT NULL,
    social_media_hours       DECIMAL(10,4) NOT NULL,
    tv_hours                 DECIMAL(10,4) NOT NULL,
    video_games_hours        DECIMAL(10,4) NULL,
    is_videogames_missing    BIT NOT NULL,
    total_daily_media_hours  DECIMAL(10,4) NOT NULL,
    mmi_score                DECIMAL(10,4) NOT NULL,
    dass_score               DECIMAL(10,4) NOT NULL,
    crt_intuitive_errors     INT NOT NULL,
    crt_reflective_score     INT NOT NULL,
    rspan_score              DECIMAL(10,4) NOT NULL,
    n_tlx_av_score           DECIMAL(10,4) NOT NULL,
    motivation_score         DECIMAL(10,4) NOT NULL,
    loaded_at                DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

/* 4. Verify Silver Tables and Rule Table Contents */
SELECT TABLE_SCHEMA, TABLE_NAME, COUNT(*) AS column_count
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'silver'
GROUP BY TABLE_SCHEMA, TABLE_NAME
ORDER BY TABLE_NAME;

SELECT rule_id, source_bronze_table, target_silver_table, column_or_metric_name, observed_bronze_defect, transformation_rule, invalid_or_missing_rule
FROM silver.nature_cleaning_rules
ORDER BY rule_id;