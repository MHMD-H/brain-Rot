# Source Contract: UKHLS Wave 15 Individual Response (o_indresp.csv)

## 1. Source, License, Version, Format, and Codebook
- **Source**: Understanding Society: The UK Household Longitudinal Study (UKHLS) - University of Essex / UK Data Service (Study SN 6614).
- **File Name**: o_indresp.csv
- **File Size**: 146,998,035 bytes (140.19 MB)
- **SHA-256 Checksum**: 456bd404d2e2ed0dd597c5ee028883ef800f09fb9c69f824aa6e875e632cc0bc
- **Version**: Wave 15 (o_)
- **Format**: Semicolon-delimited (;), UTF-8 encoded text file.
- **Codebook**: UKHLS Wave 15 questionnaire and variable documentation.

## 2. File & Column Structure (1,024 Column Limit Architecture)
- **Total Lines**: 14,870
- **Data Rows**: 14,868
- **Total Columns**: 3,483
- **SQL Server 1,024 Column Limit Resolution**:
  SQL Server has an engine-level limitation of maximum **1,024 columns** per physical table (Error 1702).
  To preserve 100% of the raw survey microdata without omitting any columns:
  - The dataset is partitioned horizontally into **4 Bronze tables**:
    1. ronze.ukhls_o_indresp_part1: Columns 1 to 900 (starts with pidp)
    2. ronze.ukhls_o_indresp_part2: Columns 901 to 1800
    3. ronze.ukhls_o_indresp_part3: Columns 1801 to 2700
    4. ronze.ukhls_o_indresp_part4: Columns 2701 to 3483 (includes survey weights and derived variables)
  - All partition tables are keyed and indexed on (pidp, _batch_id, _row_number).
  - A unified view ronze.vw_ukhls_o_indresp joins all 4 tables so queries access all 3,483 columns seamlessly.

## 3. Identifiers & Joins
- pidp: Unique cross-wave individual person identifier.
- o_hidp: Household identifier for Wave 15.
- o_pno: Person number within household.

## 4. Documented Missing-Value Codes
Negative integers are standard UKHLS survey missingness codes:
- -1: Don't know
- -2: Refusal
- -7: Proxy response
- -8: Inapplicable / routing skip
- -9: Missing / no response
*(Preserved in Bronze without modification).*

## 5. Survey Weights
All individual longitudinal and cross-sectional survey weights are preserved intact in part4 (e.g., o_indinus_lw, o_indscus_lw, o_ind5mus_lw, o_inding2_lw).
