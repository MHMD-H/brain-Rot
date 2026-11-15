# UKHLS Wave 15 Bronze Defects Report (Phase 2 - Silver)

## 1. Overview & Context

This report documents the empirical defects, structural anomalies, and data-quality issues observed during the raw ingestion and profiling of the **Understanding Society (UKHLS) Wave 15 Individual Response dataset (`o_indresp.csv`)** in the Bronze layer of the `BrainRot_DWH` Data Warehouse.

Under the Medallion Architecture guidelines for **Phase 2 — Silver (Issue #2)**, all observed defects in Bronze must be cataloged prior to applying Silver transformation and standardization rules.

---

## 2. Summary of Identified Defects in Bronze

| Defect ID | Defect Category | Description | Severity | Impact on Downstream Processing |
| :--- | :--- | :--- | :--- | :--- |
| **DEF-01** | **Structural / File Format** | Wrapped dual-header line anomaly across lines 1 and 2 | **Critical** | Caused DDL generation tools to generate empty column names `[]` for 635 derived and weighting variables. |
| **DEF-02** | **RDBMS Limitation** | Total column count (3,483 columns) exceeds SQL Server's 1,024-column limit | **Critical** | Prohibits creating a single monolithic table; required 4-part horizontal partitioning. |
| **DEF-03** | **Data Semantics** | Pervasive negative integer codes representing survey missingness (-1 to -9) | **High** | Distorts statistical aggregates (e.g., negative ages or health scores completely invalidate averages). |
| **DEF-04** | **Extreme Sparsity** | 2,856 out of 3,483 columns have >50% negative/missing values due to questionnaire routing | **Medium** | Most columns are inapplicable for general adult population analysis. |
| **DEF-05** | **Derived Variable Conflict** | Age discrepancy between household grid enumeration (`o_dvage`) and cross-wave derived age (`o_age_dv`) | **Low** | 247 participants have a 1-year discrepancy between enumeration age and longitudinal verified age. |
| **DEF-06** | **Wave Availability Scope** | Only Wave 15 was supplied in the raw data drop, whereas the proposal planned Waves 13, 14, and 15 | **Medium** | Cross-wave longitudinal change-score computation is deferred until predecessor waves are ingested. |
| **DEF-07** | **Instrument Rotation** | Dedicated social media usage module (`smuse`, `smfreq`) is absent in Wave 15 | **High** | Wave 15 rotated out the detailed social media battery, retaining only general internet use (`o_netuse`). |

---

## 3. In-Depth Defect Descriptions

### DEF-01: Dual-Header Wrapped Line Anomaly
* **Observation:** The raw CSV file `o_indresp.csv` (146,998,035 bytes) uses semicolon (`;`) delimiters. The header row is wrapped across two lines:
  - Header Line 1 contains 2,848 variable names followed by 635 trailing empty fields.
  - Header Line 2 contains 635 distinct variable names in positions 1 to 635 (all subsequent fields are empty).
  - The variable sets in Line 1 and Line 2 have **zero overlap**. Line 2 exclusively contains key derived variables (`_dv`), survey weights (`_lw`, `_xw`), classification codes (`_cc`), and income variables (`_if`).
* **Root Cause:** Export routine from Stata/SPSS wrapped variable labels or truncated wide-column exports across multiple lines.
* **Resolution in Silver:** Both header lines were merged into a single canonical mapping of 3,483 unique column names. Silver scripts reference only validated, named attributes.

---

### DEF-02: Column Count Exceeds SQL Server Maximum (3,483 vs 1,024)
* **Observation:** SQL Server has a hard limit of 1,024 columns per table or view. Attempting to create a single table or view for `o_indresp` fails with:
  `Msg 1702, Level 16: CREATE TABLE failed because column exceeds the maximum of 1024 columns.`
* **Resolution in Silver:** 
  - In Bronze, raw microdata was ingested into `bronze.uk_indresp_raw` using the single-column text pattern (bypassing the 1,024 column limit completely and avoiding row-size overflow).
  - In Silver, we apply **analytical feature selection**: rather than carrying forward 3,483 sparse columns, `silver.ukhls_person_wave` isolates the **64 strictly relevant dimensions** required for the Brain Rot research questions (mental health, loneliness, social isolation, demographics, and survey weights).

---

### DEF-03: Negative Survey Missing Value Codes
* **Observation:** UKHLS uses negative integers to represent specific non-response categories:
  - `-1`: Don't know
  - `-2`: Refusal
  - `-7`: Proxy respondent (proxy questionnaire administered)
  - `-8`: Inapplicable (question skipped due to questionnaire routing filter)
  - `-9`: Missing / Not completed
* **Empirical Counts in Wave 15 Sample (N = 14,868):**
  - `o_sclonely` (Loneliness):
    - Valid responses: 14,597 (1=8,654, 2=4,768, 3=1,175)
    - Missing codes: 271 (-8=115, -2=57, -9=45, -7=30, -1=24)
  - `o_scisolate` (Social Isolation):
    - Valid responses: 14,600 (1=8,806, 2=4,689, 3=1,105)
    - Missing codes: 268 (-8=115, -2=56, -9=45, -7=30, -1=22)
  - `o_sex`:
    - Valid responses: 14,866 (1=6,669, 2=8,197)
    - Missing codes: 2 (-9=2)
* **Resolution in Silver:** All negative values in analytical measures are converted to SQL `NULL` using `CASE WHEN TRY_CAST(col AS INT) >= 0 THEN TRY_CAST(col AS INT) ELSE NULL END`.

---

### DEF-04: Extreme Questionnaire Sparsity
* **Observation:** Of the 3,483 raw columns, 2,856 columns contain >50% negative missing codes. This is standard in complex household surveys where detailed questionnaire sections only trigger for specific sub-populations (e.g., questions regarding childcare only apply to households with children).
* **Resolution in Silver:** Analytical tables in Silver retain only general adult population metrics and well-defined derived indices, avoiding empty columnar sprawl.

---

### DEF-05: Discrepancy Between Enumerated and Longitudinal Age
* **Observation:** 
  - `o_dvage` represents the age recorded during the initial household enumeration grid.
  - `o_age_dv` represents the longitudinal verified age computed after cross-referencing multi-wave verified dates of birth.
  - Among 14,868 participants, 14,621 match exactly, while 247 participants differ by ±1 year due to birthdays occurring between enumeration and individual interview completion.
* **Resolution in Silver:** Both variables are preserved with explicit, unambiguous naming: `age_dv` (official derived age for modeling) and `dvage_enumerated` (fieldwork interview age).

---

### DEF-06 & DEF-07: Longitudinal Wave Scope & Instrument Rotation
* **Observation:** The project proposal specified evaluating loneliness and social media usage longitudinally across Waves 13, 14, and 15. However:
  1. The raw data package provided to Member 3 contained exclusively Wave 15 (`o_indresp.csv`).
  2. In UKHLS questionnaire design, the detailed social media usage battery (`smnow`, `smuse`, `smfreq`) was fielded in Waves 9, 10, and rotated back in Waves 13 and 14, but was **rotated out** of Wave 15, leaving only general internet frequency (`o_netuse`).
* **Resolution in Silver:** 
  - Adhered strictly to the golden rule from Issue #2: *"Do not invent a value for a variable that was not collected in a wave."*
  - Wave 15 schema and transformation explicitly represent Wave 15 data without imputing uncollected variables.
  - A dedicated comparability document (`silver_wave_comparability_ukhls.md`) analyzes the harmonized bridging required once Waves 13 and 14 are added.
