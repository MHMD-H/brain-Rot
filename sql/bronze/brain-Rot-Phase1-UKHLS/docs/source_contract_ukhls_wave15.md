# Source Contract: UKHLS Wave 15 Individual Response (o_indresp.csv)

## Bronze lineage addendum (21 November 2026)

`o_indresp.csv` is preserved as raw lines in `bronze.uk_indresp_raw`; `bronze.source_files.source_file_id` and `bronze.ingestion_log.batch_id` identify the registered file and load. Its two header lines supply original column names. `pidp` identifies a person within UKHLS and Wave 15 is `wave_number = 15` downstream; neither key links to another study. The catalog below supplies the file version, grain, missing codes, and weight fields. The recorded 14,868 data rows are a prior file inspection, not a fresh database count.

## 1. Source, License, Version, Format, and Codebook
- **Source**: Understanding Society: The UK Household Longitudinal Study (UKHLS) - University of Essex / UK Data Service (Study SN 6614).
- **File Name**: o_indresp.csv
- **File Size**: 146,998,035 bytes (140.19 MB)
- **SHA-256 Checksum**: 456bd404d2e2ed0dd597c5ee028883ef800f09fb9c69f824aa6e875e632cc0bc
- **Version**: Wave 15 (o_)
- **Format**: Semicolon-delimited (;), UTF-8 encoded text file.
- **Codebook**: UKHLS Wave 15 questionnaire and variable documentation.

## 2. File & Column Structure (Single-Column Raw Ingestion Architecture)
- **Total Lines**: 14,870
- **Header Rows**: 2 lines (Line 1: 3,483 columns; Line 2: 635 derived & weight column names)
- **Data Rows**: 14,868 participant responses
- **Total Columns**: 3,483 semicolon-separated variables
- **SQL Server 1,024 Column Limit Resolution**:
  SQL Server has an engine-level limitation of maximum **1,024 columns** per physical table (Error 1702), and an 8,060-byte row size limit.
  To preserve 100% of the raw survey microdata without loss or artificial table fragmentation:
  - The dataset is ingested as complete raw lines into **`bronze.uk_indresp_raw`** via `NVARCHAR(MAX)` using vertical tab delimiter (`0x0b`).
  - View **`bronze.v_uk_indresp_load`** exposes `raw_line` directly to `BULK INSERT`, loading all 14,870 records in ~2 seconds with zero row-size errors.
  - Line 1 and Line 2 dual-header column mappings are preserved exactly as received from the source.
  - Downstream Silver transformation reads directly from `bronze.uk_indresp_raw`, tokenizing analytical features on demand.

## 3. Identifiers & Joins
- `pidp`: Unique cross-wave individual person identifier (Primary Key grain).
- `o_hidp`: Household identifier for Wave 15.
- `o_pno`: Person number within household.

## 4. Documented Missing-Value Codes
Negative integers are standard UKHLS survey missingness codes:
- -1: Don't know
- -2: Refusal
- -7: Proxy response
- -8: Inapplicable / routing skip
- -9: Missing / no response
*(Preserved in Bronze without modification; eliminated to NULL in Silver).*

## 5. Survey Weights & Derived Variables
All individual longitudinal and cross-sectional survey weights (e.g., `o_indinus_lw`, `o_indscus_lw`, `o_ind5mus_lw`, `o_ind5mus_xw`) and derived variables (`o_age_dv`, `o_sf12mcs_dv`, `o_scghq1_dv`, etc.) are preserved in full fidelity within `bronze.uk_indresp_raw` and mapped to typed columns in Silver.
