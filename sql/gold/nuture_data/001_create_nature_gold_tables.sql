USE [db_nuture];
GO

IF SCHEMA_ID(N'gold') IS NULL
    EXEC(N'CREATE SCHEMA gold');
GO

DROP TABLE IF EXISTS gold.build_log;
GO

CREATE TABLE gold.build_log (
    build_id        BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    batch_id        UNIQUEIDENTIFIER NOT NULL,
    source_name     NVARCHAR(100) NOT NULL,
    target_table    NVARCHAR(128) NOT NULL,
    table_role      VARCHAR(30) NOT NULL,
    started_at      DATETIME2(3) NOT NULL,
    finished_at     DATETIME2(3) NULL,
    rows_loaded     BIGINT NOT NULL,
    status          VARCHAR(30) NOT NULL,
    message         NVARCHAR(4000) NULL
);
GO

DROP TABLE IF EXISTS gold.mart_nature_cohort_comparison_summary;
DROP TABLE IF EXISTS gold.mart_nature_interruption_impact;
DROP TABLE IF EXISTS gold.fact_nature_mendeley_cognition;
DROP TABLE IF EXISTS gold.fact_nature_task_performance;
DROP TABLE IF EXISTS gold.dim_nature_mendeley_respondent;
DROP TABLE IF EXISTS gold.dim_nature_task_phase;
DROP TABLE IF EXISTS gold.dim_nature_participant;
GO

CREATE TABLE gold.dim_nature_participant (
    participant_sk         INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    folder_id              INT NOT NULL UNIQUE,
    interrupt_group        VARCHAR(20) NOT NULL,
    suq_score              DECIMAL(10,4) NULL,
    suq_usage_tier         VARCHAR(20) NOT NULL,
    bsmars_score           DECIMAL(10,4) NULL,
    bsmars_risk_tier       VARCHAR(20) NOT NULL,
    meta_cc_score          DECIMAL(10,4) NULL,
    meta_pos_score         DECIMAL(10,4) NULL,
    meta_csc_score         DECIMAL(10,4) NULL,
    meta_neg_score         DECIMAL(10,4) NULL,
    meta_nc_score          DECIMAL(10,4) NULL,
    meta_total_score       DECIMAL(10,4) NULL,
    engage_score           DECIMAL(10,4) NULL,
    completed_ld_task      BIT NOT NULL,
    completed_pm_task      BIT NOT NULL,
    tasks_completed_count  INT NOT NULL,
    completion_status      VARCHAR(30) NOT NULL,
    created_at             DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

CREATE TABLE gold.dim_nature_task_phase (
    task_phase_sk          INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    task_code              VARCHAR(10) NOT NULL,
    task_name              VARCHAR(50) NOT NULL,
    measure_phase          VARCHAR(10) NOT NULL,
    phase_order            INT NOT NULL,
    is_evaluated_ddm_phase BIT NOT NULL,
    created_at             DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT UQ_gold_dim_nature_task_phase UNIQUE (task_code, measure_phase)
);
GO

CREATE TABLE gold.dim_nature_mendeley_respondent (
    respondent_sk          INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    participant_id         VARCHAR(50) NOT NULL UNIQUE,
    id_format_type         VARCHAR(20) NOT NULL,
    age_years              INT NULL,
    age_group              VARCHAR(20) NOT NULL,
    is_age_missing         BIT NOT NULL,
    gender_code            INT NOT NULL,
    gender_label           VARCHAR(20) NOT NULL,
    mmi_tier               VARCHAR(20) NOT NULL,
    created_at             DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

CREATE TABLE gold.fact_nature_task_performance (
    task_perf_fact_id         BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    participant_sk            INT NOT NULL,
    task_phase_sk             INT NOT NULL,
    folder_id                 INT NOT NULL,
    interrupt_group           VARCHAR(20) NOT NULL,
    accuracy                  DECIMAL(10,6) NOT NULL,
    error_rate                DECIMAL(10,6) NOT NULL,
    drift_rate                DECIMAL(12,6) NOT NULL,
    diffusion_noise           DECIMAL(12,6) NOT NULL,
    decision_bound            DECIMAL(12,6) NOT NULL,
    non_decision_time_sec     DECIMAL(12,6) NOT NULL,
    caution_efficiency_ratio  DECIMAL(12,6) NULL,
    total_trials_count        INT NOT NULL,
    responded_trials_count    INT NOT NULL,
    timeout_trials_count      INT NOT NULL,
    correct_trials_count      INT NOT NULL,
    mean_rt_seconds           DECIMAL(12,6) NULL,
    mean_rt_milliseconds      DECIMAL(12,3) NULL,
    sd_rt_seconds             DECIMAL(12,6) NULL,
    created_at                DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT UQ_gold_fact_nature_task_perf UNIQUE (participant_sk, task_phase_sk),
    CONSTRAINT FK_gold_fact_task_participant FOREIGN KEY (participant_sk)
        REFERENCES gold.dim_nature_participant(participant_sk),
    CONSTRAINT FK_gold_fact_task_phase FOREIGN KEY (task_phase_sk)
        REFERENCES gold.dim_nature_task_phase(task_phase_sk)
);
GO

CREATE TABLE gold.fact_nature_mendeley_cognition (
    mendeley_fact_id          BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    respondent_sk             INT NOT NULL UNIQUE,
    participant_id            VARCHAR(50) NOT NULL,
    social_media_hours        DECIMAL(10,4) NOT NULL,
    tv_hours                  DECIMAL(10,4) NOT NULL,
    video_games_hours         DECIMAL(10,4) NULL,
    is_videogames_missing     BIT NOT NULL,
    total_daily_media_hours   DECIMAL(10,4) NOT NULL,
    mmi_score                 DECIMAL(10,4) NOT NULL,
    dass_score                DECIMAL(10,4) NOT NULL,
    crt_intuitive_errors      INT NOT NULL,
    crt_reflective_score      INT NOT NULL,
    rspan_score               DECIMAL(10,4) NOT NULL,
    n_tlx_av_score            DECIMAL(10,4) NOT NULL,
    motivation_score          DECIMAL(10,4) NOT NULL,
    created_at                DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT FK_gold_fact_mendeley_respondent FOREIGN KEY (respondent_sk)
        REFERENCES gold.dim_nature_mendeley_respondent(respondent_sk)
);
GO

CREATE TABLE gold.mart_nature_interruption_impact (
    impact_row_id               INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    interrupt_group             VARCHAR(20) NOT NULL,
    task_code                   VARCHAR(10) NOT NULL,
    task_name                   VARCHAR(50) NOT NULL,
    participant_count           INT NOT NULL,
    avg_pre_accuracy            DECIMAL(10,6) NOT NULL,
    avg_post_accuracy           DECIMAL(10,6) NOT NULL,
    avg_accuracy_delta          DECIMAL(10,6) NOT NULL,
    avg_pre_drift_rate          DECIMAL(12,6) NOT NULL,
    avg_post_drift_rate         DECIMAL(12,6) NOT NULL,
    avg_drift_rate_delta        DECIMAL(12,6) NOT NULL,
    avg_pre_rt_ms               DECIMAL(12,3) NOT NULL,
    avg_post_rt_ms              DECIMAL(12,3) NOT NULL,
    avg_rt_delta_ms             DECIMAL(12,3) NOT NULL,
    avg_bsmars_score            DECIMAL(10,4) NOT NULL,
    avg_suq_score               DECIMAL(10,4) NOT NULL,
    avg_meta_total_score        DECIMAL(10,4) NOT NULL,
    created_at                  DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT UQ_gold_mart_interruption_impact UNIQUE (interrupt_group, task_code)
);
GO

CREATE TABLE gold.mart_nature_cohort_comparison_summary (
    cohort_summary_id           INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    study_cohort_name           VARCHAR(100) NOT NULL,
    sub_group_label             VARCHAR(50) NOT NULL,
    participant_count           INT NOT NULL,
    primary_media_metric_name    VARCHAR(100) NOT NULL,
    avg_primary_media_score     DECIMAL(12,4) NOT NULL,
    secondary_media_metric_name VARCHAR(100) NOT NULL,
    avg_secondary_media_score   DECIMAL(12,4) NOT NULL,
    cognitive_metric_name       VARCHAR(100) NOT NULL,
    avg_cognitive_performance   DECIMAL(12,4) NOT NULL,
    workload_or_caution_metric  VARCHAR(100) NOT NULL,
    avg_workload_or_caution     DECIMAL(12,4) NOT NULL,
    created_at                  DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

SELECT TABLE_SCHEMA, TABLE_NAME, COUNT(*) AS column_count
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'gold'
  AND (TABLE_NAME LIKE '%nature%' OR TABLE_NAME = 'build_log')
GROUP BY TABLE_SCHEMA, TABLE_NAME
ORDER BY TABLE_NAME;