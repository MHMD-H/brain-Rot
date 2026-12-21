# UKHLS positional transformation reference

Canonical technical appendix. Rules below preserve the implemented Wave15 source mapping; historical prose is not current execution evidence. Current database: main-db. Verify positions against the exact two-header file release.

# UKHLS Wave 15 Column Cleaning Rules & Transformation Catalog (Phase 2 - Silver)

## 1. Scope & Architectural Policy

This document defines the formal data-cleansing, type-casting, and standardization rules applied to transform raw UKHLS Wave 15 survey data from the canonical Bronze table (`bronze.uk_indresp_raw`) into the standardized Silver table (`silver.ukhls_person_wave`).

### Fundamental Data Policies:
1. **Source Table:** Data is sourced directly from `bronze.uk_indresp_raw`, where rows 1 and 2 represent the dual header lines, and rows 3 through 14,870 represent the 14,868 participant responses.
2. **Longitudinal Identity Policy:** Every record must be uniquely identified by `(pidp, wave_number)`. Where `pidp` is null, non-numeric, or $\le 0$, the record is rejected and logged to `silver.ukhls_rejected_records`.
3. **Missing Value Policy:** Negative integers representing survey missing codes (`-1` = Don't know, `-2` = Refusal, `-7` = Proxy, `-8` = Inapplicable/routing skip, `-9` = Missing) are converted strictly to SQL `NULL` for all numeric and analytical measures.
4. **No-Invention Policy:** Under no circumstance may missing values or uncollected survey modules (e.g., social media battery rotated out of Wave 15) be synthetically imputed or backfilled.
5. **Typing Policy:** All raw string tokens are converted to strongly-typed SQL Server native data types (`BIGINT`, `INT`, `TINYINT`, `DECIMAL`, `FLOAT`).

---

## 2. Comprehensive Column Rules & Ordinal Mapping Table

| Variable Name in Raw Header | Ordinal Index in `raw_line` | Silver Target Column | Silver Data Type | Observed Issue in Bronze | Transformation Rule / SQL Logic | Handling of Invalid / Missing Values |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| `pidp` | 1 | `pidp` | `BIGINT` | Stored as text. Must be positive cross-wave ID. | `TRY_CAST(val AS BIGINT)` | If NULL or $\le 0$, reject row to `silver.ukhls_rejected_records`. |
| *(Literal)* | N/A | `wave_number` | `TINYINT` | Implicit in file name prefix `o_`. | `15` | Constant value `15`. |
| *(Literal)* | N/A | `wave_code` | `CHAR(1)` | Letter code in UKHLS nomenclature. | `'o'` | Constant value `'o'`. |
| `o_hidp` | 3 | `hidp` | `BIGINT` | Household ID stored as text. | `CASE WHEN TRY_CAST(val AS BIGINT) > 0 THEN TRY_CAST(val AS BIGINT) END` | Negative/Zero $\to$ `NULL`. |
| `o_pno` | 4 | `pno` | `INT` | Person number within household. | `CASE WHEN TRY_CAST(val AS INT) > 0 THEN TRY_CAST(val AS INT) END` | Negative/Zero $\to$ `NULL`. |
| `o_hhorig` | 5 | `household_origin`| `INT` | Household origin code. | `CASE WHEN TRY_CAST(val AS INT) > 0 THEN TRY_CAST(val AS INT) END` | Missing/Negative $\to$ `NULL`. |
| `o_memorig` | 6 | `member_origin` | `INT` | Sample member origin code. | `CASE WHEN TRY_CAST(val AS INT) > 0 THEN TRY_CAST(val AS INT) END` | Missing/Negative $\to$ `NULL`. |
| `o_psu` | 7 | `psu` | `BIGINT` | Primary Sampling Unit code. | `CASE WHEN TRY_CAST(val AS BIGINT) > 0 THEN TRY_CAST(val AS BIGINT) END` | Missing/Negative $\to$ `NULL`. |
| `o_strata` | 8 | `strata` | `BIGINT` | Sampling stratum code. | `CASE WHEN TRY_CAST(val AS BIGINT) > 0 THEN TRY_CAST(val AS BIGINT) END` | Missing/Negative $\to$ `NULL`. |
| `o_sampst` | 9 | `sampling_status` | `INT` | Sample status indicator. | `CASE WHEN TRY_CAST(val AS INT) > 0 THEN TRY_CAST(val AS INT) END` | Missing/Negative $\to$ `NULL`. |
| `o_month` | 10 | `interview_month` | `INT` | Calendar month of interview (1-12). | `CASE WHEN TRY_CAST(val AS INT) BETWEEN 1 AND 12 THEN TRY_CAST(val AS INT) END` | Missing/Negative $\to$ `NULL`. |
| `o_quarter` | 11 | `interview_quarter`| `INT` | Fieldwork quarter (1-4). | `CASE WHEN TRY_CAST(val AS INT) BETWEEN 1 AND 4 THEN TRY_CAST(val AS INT) END` | Missing/Negative $\to$ `NULL`. |
| `o_ioutcome`| 13 | `interview_outcome`| `INT` | Fieldwork outcome code (11=Full, 21=Proxy). | `CASE WHEN TRY_CAST(val AS INT) > 0 THEN TRY_CAST(val AS INT) END` | Missing/Negative $\to$ `NULL`. |
| `o_sex` | 14 | `sex` | `TINYINT` | Biological sex: 1=Male, 2=Female. Contains two `-9` missing codes in raw data. | `CASE WHEN TRY_CAST(val AS INT) IN (1, 2) THEN TRY_CAST(val AS TINYINT) END` | Negative codes (-9) $\to$ `NULL`. |
| `o_sex` | 14 | `sex_label` | `VARCHAR(10)` | Derived reporting text label. | `CASE WHEN val='1' THEN 'Male' WHEN val='2' THEN 'Female' ELSE 'Unknown' END` | Unmapped $\to$ `'Unknown'`. |
| `o_dvage` | 15 | `dvage_enumerated` | `INT` | Enumerated household grid age. | `CASE WHEN TRY_CAST(val AS INT) >= 0 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. |
| `o_birthy` | 16 | `birth_year` | `INT` | 4-digit calendar year of birth. | `CASE WHEN TRY_CAST(val AS INT) >= 1900 THEN TRY_CAST(val AS INT) END` | Negative/Pre-1900 $\to$ `NULL`. |
| `o_jbstat` | 235 | `employment_status`| `INT` | Current economic activity status. | `CASE WHEN TRY_CAST(val AS INT) >= 0 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. |
| `o_health` | 410 | `general_health` | `INT` | 1=Excellent, 2=Very Good, 3=Good, 4=Fair, 5=Poor. | `CASE WHEN TRY_CAST(val AS INT) BETWEEN 1 AND 5 THEN TRY_CAST(val AS INT) END` | Negative codes (-1, -2) $\to$ `NULL`. |
| `o_socialkid`| 1860 | `social_with_kids` | `INT` | Social interaction with children indicator. | `CASE WHEN TRY_CAST(val AS INT) >= 0 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. |
| `o_scghqa`..`l`| 2095..2106 | `ghq_concentration`..`ghq_reasonably_happy` | `INT` | 12 GHQ-12 individual question items (1 to 4). | `CASE WHEN TRY_CAST(val AS INT) BETWEEN 1 AND 4 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. |
| `o_sclfsat1`..`7`, `o_sclfsato` | 2107..2111 | `life_sat_health`..`life_sat_overall` | `INT` | Life satisfaction dimensions (1 to 7 scale). | `CASE WHEN TRY_CAST(val AS INT) BETWEEN 1 AND 7 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. |
| `o_scisolate`| 2114 | `social_isolation` | `INT` | 1=Hardly ever/never, 2=Some of the time, 3=Often. | `CASE WHEN TRY_CAST(val AS INT) BETWEEN 1 AND 3 THEN TRY_CAST(val AS INT) END` | Negative (-1, -2, -7, -8, -9) $\to$ `NULL`. |
| `o_scisolate`| 2114 | `social_isolation_label` | `VARCHAR(30)` | Human-readable reporting label. | `CASE WHEN val='1' THEN 'Hardly ever/never' WHEN val='2' THEN 'Some of the time' WHEN val='3' THEN 'Often' ELSE NULL END` | Missing $\to$ `NULL`. |
| `o_sclonely` | 2115 | `loneliness` | `INT` | 1=Hardly ever/never, 2=Some of the time, 3=Often. | `CASE WHEN TRY_CAST(val AS INT) BETWEEN 1 AND 3 THEN TRY_CAST(val AS INT) END` | Negative (-1, -2, -7, -8, -9) $\to$ `NULL`. |
| `o_sclonely` | 2115 | `loneliness_label` | `VARCHAR(30)` | Human-readable reporting label. | `CASE WHEN val='1' THEN 'Hardly ever/never' WHEN val='2' THEN 'Some of the time' WHEN val='3' THEN 'Often' ELSE NULL END` | Missing $\to$ `NULL`. |
| `o_netuse` | 3158 | `net_use` | `INT` | Internet use frequency. (Mostly `-8` in Wave 15). | `CASE WHEN TRY_CAST(val AS INT) >= 0 THEN TRY_CAST(val AS INT) END` | Routing skip (-8) $\to$ `NULL`. |
| `o_age_dv` | 3343 | `age_dv` | `INT` | Cleaned derived longitudinal age. | `CASE WHEN TRY_CAST(val AS INT) >= 0 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. Range 16-105. |
| `o_marstat_dv`| 3349 | `marital_status` | `INT` | Derived de facto marital status. | `CASE WHEN TRY_CAST(val AS INT) >= 0 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. |
| `o_ethn_dv` | 3364 | `ethnicity` | `INT` | Derived ethnic group classification. | `CASE WHEN TRY_CAST(val AS INT) >= 0 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. |
| `o_fimnnet_dv`| 3370 | `net_monthly_income` | `DECIMAL(18,4)`| Total net personal monthly income in GBP. | `CASE WHEN TRY_CAST(val AS DECIMAL(18,4)) >= 0 THEN TRY_CAST(val AS DECIMAL(18,4)) END` | Negative $\to$ `NULL`. |
| `o_gor_dv` | 3375 | `government_office_region`| `INT` | UK Government Office Region. | `CASE WHEN TRY_CAST(val AS INT) >= 0 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. |
| `o_urban_dv` | 3376 | `urban_rural` | `INT` | 1=Urban, 2=Rural classification. | `CASE WHEN TRY_CAST(val AS INT) >= 0 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. |
| `o_agegr13_dv`| 3382 | `age_group_13` | `INT` | 13-category grouped age. | `CASE WHEN TRY_CAST(val AS INT) >= 0 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. |
| `o_nchild_dv`| 3390 | `num_children` | `INT` | Number of dependent children in household. | `CASE WHEN TRY_CAST(val AS INT) >= 0 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. |
| `o_hiqual_dv`| 3413 | `highest_qualification` | `INT` | Derived highest educational attainment. | `CASE WHEN TRY_CAST(val AS INT) >= 0 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. |
| `o_jbft_dv` | 3419 | `job_full_time` | `INT` | 1=Full-time, 2=Part-time. | `CASE WHEN TRY_CAST(val AS INT) >= 0 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. |
| `o_scghq1_dv`| 3456 | `ghq_score_likert` | `INT` | GHQ-12 Likert total score (0 to 36). | `CASE WHEN TRY_CAST(val AS INT) BETWEEN 0 AND 36 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. |
| `o_scghq2_dv`| 3457 | `ghq_score_caseness`| `INT` | GHQ-12 Caseness score (0 to 12). | `CASE WHEN TRY_CAST(val AS INT) BETWEEN 0 AND 12 THEN TRY_CAST(val AS INT) END` | Negative $\to$ `NULL`. |
| `o_sf12pcs_dv`| 3458 | `sf12_physical_component` | `DECIMAL(6,2)` | SF-12 Physical summary score. | `CASE WHEN TRY_CAST(val AS DECIMAL(6,2)) >= 0 THEN TRY_CAST(val AS DECIMAL(6,2)) END` | Negative (-7, -8, -9) $\to$ `NULL`. |
| `o_sf12mcs_dv`| 3459 | `sf12_mental_component` | `DECIMAL(6,2)` | SF-12 Mental summary score. | `CASE WHEN TRY_CAST(val AS DECIMAL(6,2)) >= 0 THEN TRY_CAST(val AS DECIMAL(6,2)) END` | Negative (-7, -8, -9) $\to$ `NULL`. |
| `o_indinus_lw`| 3476 | `weight_indinus_lw` | `FLOAT` | Individual longitudinal weight GB/UK. | `CASE WHEN TRY_CAST(val AS FLOAT) >= 0 THEN TRY_CAST(val AS FLOAT) END` | Negative $\to$ `NULL`. |
| `o_indinub_lw`| 3477 | `weight_indinub_lw` | `FLOAT` | Individual longitudinal weight UKHLS+BHPS. | `CASE WHEN TRY_CAST(val AS FLOAT) >= 0 THEN TRY_CAST(val AS FLOAT) END` | Negative $\to$ `NULL`. |
| `o_indscus_lw`| 3479 | `weight_indscus_lw` | `FLOAT` | Self-completion longitudinal weight GB/UK. | `CASE WHEN TRY_CAST(val AS FLOAT) >= 0 THEN TRY_CAST(val AS FLOAT) END` | Negative $\to$ `NULL`. |
| `o_indscub_lw`| 3480 | `weight_indscub_lw` | `FLOAT` | Self-completion longitudinal weight UKHLS+BHPS. | `CASE WHEN TRY_CAST(val AS FLOAT) >= 0 THEN TRY_CAST(val AS FLOAT) END` | Negative $\to$ `NULL`. |
| `o_ind5mus_lw`| 3482 | `weight_ind5mus_lw` | `FLOAT` | 5-wave longitudinal weight. | `CASE WHEN TRY_CAST(val AS FLOAT) >= 0 THEN TRY_CAST(val AS FLOAT) END` | Negative $\to$ `NULL`. |
| `o_ind5mus_xw`| 3483 | `weight_ind5mus_xw` | `FLOAT` | Cross-sectional individual weight. | `CASE WHEN TRY_CAST(val AS FLOAT) >= 0 THEN TRY_CAST(val AS FLOAT) END` | Negative $\to$ `NULL`. |
