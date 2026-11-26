USE [db_nuture];

GO

IF OBJECT_ID(N'bronze.ingestion_log', N'U') IS NULL
BEGIN
CREATE TABLE bronze.ingestion_log (
ingestion_id BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
batch_id UNIQUEIDENTIFIER NOT NULL,
source_name NVARCHAR(100) NOT NULL,
source_file_id BIGINT NULL,
target_table NVARCHAR(257) NOT NULL,
started_at DATETIME2(3) NOT NULL,
finished_at DATETIME2(3) NULL,
rows_read BIGINT NULL,
rows_loaded BIGINT NULL,
status VARCHAR(30) NOT NULL,
message NVARCHAR(4000) NULL
);
END;

GO

DELETE FROM bronze.ingestion_log
WHERE target_table IN (
N'bronze.ukhls_mendeley_raw', N'bronze.ukhls_q_raw',
N'bronze.ukhls_acc_raw', N'bronze.ukhls_ddm_raw', N'bronze.ukhls_rt_raw'
) OR source_name = N'Nature_Cognitive';

DELETE FROM bronze.source_files
WHERE file_name IN (N'mendeley_data.csv.csv', N'q.csv', N'acc.csv', N'ddm.csv', N'rt.csv')
OR source_name = N'Nature_Cognitive';

DROP PROCEDURE IF EXISTS bronze.load_ukhls_bronze;

DROP TABLE IF EXISTS bronze.ukhls_mendeley_raw;

DROP TABLE IF EXISTS bronze.ukhls_q_raw;

DROP TABLE IF EXISTS bronze.ukhls_acc_raw;

DROP TABLE IF EXISTS bronze.ukhls_ddm_raw;

DROP TABLE IF EXISTS bronze.ukhls_rt_raw;

GO

DROP TABLE IF EXISTS bronze.nature_q_raw;

GO

CREATE TABLE bronze.nature_q_raw (
folder_id VARCHAR(50) NULL,
interrupt VARCHAR(50) NULL,
SUQ VARCHAR(50) NULL,
BSMARS VARCHAR(50) NULL,
META_CC VARCHAR(50) NULL,
META_POS VARCHAR(50) NULL,
META_CSC VARCHAR(50) NULL,
META_NEG VARCHAR(50) NULL,
META_NC VARCHAR(50) NULL,
ENGAGE VARCHAR(50) NULL
);

GO

DROP TABLE IF EXISTS bronze.nature_acc_raw;

GO

CREATE TABLE bronze.nature_acc_raw (
folder_id VARCHAR(50) NULL,
task VARCHAR(50) NULL,
interrupt VARCHAR(50) NULL,
measure VARCHAR(50) NULL,
accuracy VARCHAR(50) NULL
);

GO

DROP TABLE IF EXISTS bronze.nature_ddm_raw;

GO

CREATE TABLE bronze.nature_ddm_raw (
folder_id VARCHAR(50) NULL,
interrupt VARCHAR(50) NULL,
task VARCHAR(50) NULL,
measure VARCHAR(50) NULL,
drift VARCHAR(50) NULL,
noise VARCHAR(50) NULL,
bound VARCHAR(50) NULL,
nondectime VARCHAR(50) NULL
);

GO

DROP TABLE IF EXISTS bronze.nature_rt_raw;

GO

CREATE TABLE bronze.nature_rt_raw (
folder_id VARCHAR(50) NULL,
task VARCHAR(50) NULL,
interrupt VARCHAR(50) NULL,
measure VARCHAR(50) NULL,
stimulus VARCHAR(255) NULL,
success VARCHAR(50) NULL,
correct VARCHAR(50) NULL,
rt VARCHAR(50) NULL
);

GO

DROP TABLE IF EXISTS bronze.nature_mendeley_raw;

GO

CREATE TABLE bronze.nature_mendeley_raw (
ID VARCHAR(50) NULL,
Age VARCHAR(50) NULL,
Gender VARCHAR(50) NULL,
[Social media] VARCHAR(50) NULL,
TV VARCHAR(50) NULL,
VideoGames VARCHAR(50) NULL,
MMI VARCHAR(50) NULL,
DASS VARCHAR(50) NULL,
CRT_Intuitive VARCHAR(50) NULL,
RSPAN VARCHAR(50) NULL,
N_TLX_Av VARCHAR(50) NULL,
Motivation VARCHAR(50) NULL
);

GO

INSERT INTO bronze.source_files (source_name, source_url, file_name, file_version, file_size_bytes, sha256_hex, recorded_row_count, recorded_column_count)
VALUES
(N'Nature_Cognitive', N'https://doi.org/10.1038/s41598-025-92108-x', N'q.csv', N'v1.0', 2813, 'fb4478b359fac113b59768e9336a23611662f7fef3f10052eb14bdaf9f6e9e51', 60, 10),
(N'Nature_Cognitive', N'https://doi.org/10.1038/s41598-025-92108-x', N'acc.csv', N'v1.0', 7514, '95f8670442e5b4d565e95a3551acff192cf7c3a0bc99aa50b21eb7a974b60789', 240, 5),
(N'Nature_Cognitive', N'https://doi.org/10.1038/s41598-025-92108-x', N'ddm.csv', N'v1.0', 22044, '3c41552c328242a57acce544ebc8b6f830a8bee08560795eb7d834c7bd090890', 240, 8),
(N'Nature_Cognitive', N'https://doi.org/10.1038/s41598-025-92108-x', N'rt.csv', N'v1.0', 1118878, '77d37b3f142cf3587f9e2c498610bccce8f9bf9423320210cbb44c4733e19912', 21480, 8),
(N'Nature_Cognitive', N'https://data.mendeley.com/', N'mendeley_data.csv.csv', N'v1.0', 13565, '47bc18022fb4e59c184105dd445bddb12cd2e68232ca0600dbc401f00df1b037', 321, 12);

GO

SELECT TABLE_SCHEMA, TABLE_NAME, COUNT(*) AS column_count
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'bronze' AND TABLE_NAME LIKE 'nature_%'
GROUP BY TABLE_SCHEMA, TABLE_NAME
ORDER BY TABLE_NAME;

SELECT source_file_id, source_name, file_name, file_version, file_size_bytes, sha256_hex, recorded_row_count, recorded_column_count
FROM bronze.source_files
WHERE source_name = N'Nature_Cognitive'
ORDER BY source_file_id;
