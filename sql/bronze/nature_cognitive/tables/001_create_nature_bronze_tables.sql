/* =========================================================================
   Step 2: Clean Up Misnamed Objects & Create Nature Cognitive Bronze Tables
   Database: [brain rot]
   File Path: sql/bronze/nature_cognitive/tables/001_create_nature_bronze_tables.sql
   ========================================================================= */
USE [brain rot];
GO

-- 1. Clean up previously misnamed UKHLS objects & metadata rows
DELETE FROM bronze.ingestion_log 
WHERE target_table IN (
    N'bronze.ukhls_mendeley_raw', N'bronze.ukhls_q_raw', 
    N'bronze.ukhls_acc_raw', N'bronze.ukhls_ddm_raw', N'bronze.ukhls_rt_raw'
);

DELETE FROM bronze.source_files 
WHERE file_name IN (N'mendeley_data.csv.csv', N'q.csv', N'acc.csv', N'ddm.csv', N'rt.csv');

DROP PROCEDURE IF EXISTS bronze.load_ukhls_bronze;
DROP TABLE IF EXISTS bronze.ukhls_mendeley_raw;
DROP TABLE IF EXISTS bronze.ukhls_q_raw;
DROP TABLE IF EXISTS bronze.ukhls_acc_raw;
DROP TABLE IF EXISTS bronze.ukhls_ddm_raw;
DROP TABLE IF EXISTS bronze.ukhls_rt_raw;
GO

-- 2. Create Nature Cognitive Bronze Raw Tables (Separate table per file structure & grain)

-- Table 1: Questionnaire (`q.csv` — 60 rows, 10 columns, Participant Grain)
DROP TABLE IF EXISTS bronze.nature_q_raw;
CREATE TABLE bronze.nature_q_raw (
    folder_id VARCHAR(50) NULL,
    interrupt VARCHAR(50) NULL,
    SUQ       VARCHAR(50) NULL,
    BSMARS    VARCHAR(50) NULL,
    META_CC   VARCHAR(50) NULL,
    META_POS  VARCHAR(50) NULL,
    META_CSC  VARCHAR(50) NULL,
    META_NEG  VARCHAR(50) NULL,
    META_NC   VARCHAR(50) NULL,
    ENGAGE    VARCHAR(50) NULL
);
GO

-- Table 2: Task Accuracy Results (`acc.csv` — 240 rows, 5 columns, Participant x Task x Phase Grain)
DROP TABLE IF EXISTS bronze.nature_acc_raw;
CREATE TABLE bronze.nature_acc_raw (
    folder_id VARCHAR(50) NULL,
    task      VARCHAR(50) NULL,
    interrupt VARCHAR(50) NULL,
    measure   VARCHAR(50) NULL,
    accuracy  VARCHAR(50) NULL
);
GO

-- Table 3: Drift Diffusion Model Task Results (`ddm.csv` — 240 rows, 8 columns, Participant x Task x Phase Grain)
DROP TABLE IF EXISTS bronze.nature_ddm_raw;
CREATE TABLE bronze.nature_ddm_raw (
    folder_id  VARCHAR(50) NULL,
    interrupt  VARCHAR(50) NULL,
    task       VARCHAR(50) NULL,
    measure    VARCHAR(50) NULL,
    drift      VARCHAR(50) NULL,
    noise      VARCHAR(50) NULL,
    bound      VARCHAR(50) NULL,
    nondectime VARCHAR(50) NULL
);
GO

-- Table 4: Trial-Level Reaction Times (`rt.csv` — 21,480 rows, 8 columns, Trial Grain — Not Aggregated)
DROP TABLE IF EXISTS bronze.nature_rt_raw;
CREATE TABLE bronze.nature_rt_raw (
    folder_id VARCHAR(50)  NULL,
    task      VARCHAR(50)  NULL,
    interrupt VARCHAR(50)  NULL,
    measure   VARCHAR(50)  NULL,
    stimulus  VARCHAR(255) NULL,
    success   VARCHAR(50)  NULL,
    correct   VARCHAR(50)  NULL,
    rt        VARCHAR(50)  NULL
);
GO

-- Table 5: Cognitive & Media Multitasking Survey (`mendeley_data.csv.csv` — 321 rows, 12 columns, Participant Grain)
DROP TABLE IF EXISTS bronze.nature_mendeley_raw;
CREATE TABLE bronze.nature_mendeley_raw (
    ID              VARCHAR(50) NULL,
    Age             VARCHAR(50) NULL,
    Gender          VARCHAR(50) NULL,
    [Social media]  VARCHAR(50) NULL,
    TV              VARCHAR(50) NULL,
    VideoGames      VARCHAR(50) NULL,
    MMI             VARCHAR(50) NULL,
    DASS            VARCHAR(50) NULL,
    CRT_Intuitive   VARCHAR(50) NULL,
    RSPAN           VARCHAR(50) NULL,
    N_TLX_Av        VARCHAR(50) NULL,
    Motivation      VARCHAR(50) NULL
);
GO

-- 3. Register the 5 Nature Cognitive files in bronze.source_files
INSERT INTO bronze.source_files (source_name, source_url, file_name, file_version, file_size_bytes, sha256_hex, recorded_row_count, recorded_column_count)
VALUES 
(N'Nature_Cognitive', N'https://doi.org/10.1038/s41598-025-92108-x', N'q.csv', N'v1.0', 2813, 'fb4478b359fac113b59768e9336a23611662f7fef3f10052eb14bdaf9f6e9e51', 60, 10),
(N'Nature_Cognitive', N'https://doi.org/10.1038/s41598-025-92108-x', N'acc.csv', N'v1.0', 7514, '95f8670442e5b4d565e95a3551acff192cf7c3a0bc99aa50b21eb7a974b60789', 240, 5),
(N'Nature_Cognitive', N'https://doi.org/10.1038/s41598-025-92108-x', N'ddm.csv', N'v1.0', 22044, '3c41552c328242a57acce544ebc8b6f830a8bee08560795eb7d834c7bd090890', 240, 8),
(N'Nature_Cognitive', N'https://doi.org/10.1038/s41598-025-92108-x', N'rt.csv', N'v1.0', 1118878, '77d37b3f142cf3587f9e2c498610bccce8f9bf9423320210cbb44c4733e19912', 21480, 8),
(N'Nature_Cognitive', N'https://data.mendeley.com/', N'mendeley_data.csv.csv', N'v1.0', 13565, '47bc18022fb4e59c184105dd445bddb12cd2e68232ca0600dbc401f00df1b037', 321, 12);
GO

-- 4. Verify Only Nature_Cognitive Tables & Source Files Exist
SELECT TABLE_SCHEMA, TABLE_NAME, COUNT(*) AS column_count
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'bronze' AND TABLE_NAME LIKE 'nature_%'
GROUP BY TABLE_SCHEMA, TABLE_NAME
ORDER BY TABLE_NAME;

SELECT source_file_id, source_name, file_name, file_version, file_size_bytes, sha256_hex, recorded_row_count, recorded_column_count
FROM bronze.source_files
WHERE source_name = N'Nature_Cognitive'
ORDER BY source_file_id;