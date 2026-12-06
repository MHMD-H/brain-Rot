# Gold Layer Architectural Design: UKHLS Loneliness Trends Mart

## 1. Overview & Research Alignment
The **Gold Layer** represents the curated, consumption-ready analytical tier of the **Brain Rot Data Warehouse**. Following the Kimball Dimensional Modeling methodology and Medallion Architecture guidelines, this layer delivers source-specific, highly optimized data structures tailored for exploratory **Data Mining (Clustering, Association Rule Mining, and Longitudinal Trends Analysis)**.

Within the project's multi-source framework:
- **Dataset:** Understanding Society: The UK Household Longitudinal Study (UKHLS) Wave 15 (`o_indresp.csv`)
- **Assigned Dataset Owner:** Member 3 (Longitudinal Social Isolation & Loneliness Track)
- **Target Gold Mart:** `gold.loneliness_trends_mart`
- **Granularity:** Exactly **one record per individual survey respondent per survey wave** (`pidp`, `wave_number = 15`).

---

## 2. Dimensional Model Architecture (Star Schema)

The UKHLS Gold Mart is implemented as a **Constellation / Star Schema** featuring a central fact table surrounded by **11 Conformed Dimension Tables**:

```mermaid
erDiagram
    DIM_SEX ||--o{ FACT_LONELINESS_TRENDS_MART : "sex_key"
    DIM_AGE_GROUP ||--o{ FACT_LONELINESS_TRENDS_MART : "age_group_key"
    DIM_REGION ||--o{ FACT_LONELINESS_TRENDS_MART : "region_key"
    DIM_MARITAL_STATUS ||--o{ FACT_LONELINESS_TRENDS_MART : "marital_key"
    DIM_ETHNICITY ||--o{ FACT_LONELINESS_TRENDS_MART : "ethnicity_key"
    DIM_QUALIFICATION ||--o{ FACT_LONELINESS_TRENDS_MART : "qualification_key"
    DIM_EMPLOYMENT ||--o{ FACT_LONELINESS_TRENDS_MART : "employment_key"
    DIM_HEALTH_CATEGORY ||--o{ FACT_LONELINESS_TRENDS_MART : "health_key"
    DIM_LONELINESS_LEVEL ||--o{ FACT_LONELINESS_TRENDS_MART : "loneliness_key"
    DIM_ISOLATION_LEVEL ||--o{ FACT_LONELINESS_TRENDS_MART : "isolation_key"
    DIM_GHQ_SEVERITY ||--o{ FACT_LONELINESS_TRENDS_MART : "ghq_severity_key"

    FACT_LONELINESS_TRENDS_MART {
        bigint pidp PK
        tinyint wave_number PK
        int age
        decimal net_monthly_income
        int general_health_score
        int ghq_likert_score
        int ghq_caseness_score
        decimal sf12_physical
        decimal sf12_mental
        decimal life_sat_mean
        float weight_individual_lw
        float weight_self_completion_lw
        bit flag_lonely
        bit flag_isolated
        bit flag_distressed
        bit flag_poor_health
    }
```

---

## 3. Conformed Dimension Inventory

| Dimension Table | Key Column | Description & Codes | Type |
|---|---|---|---|
| `gold.dim_sex` | `sex_key` | Biological sex: 1=Male, 2=Female, 0=Unknown | Type 0 (Static) |
| `gold.dim_age_group` | `age_group_key` | 7 Analytical bands: 16-24 (Young Adult), 25-34, 35-44, 45-54, 55-64, 65-74, 75+ (Elderly) | Type 0 (Static) |
| `gold.dim_region` | `region_key` | 12 UK Government Office Regions (North East, London, Scotland, Wales, NI, etc.) | Type 0 (Static) |
| `gold.dim_marital_status` | `marital_key` | Marital & civil partnership status (Single, Married, Divorced, Widowed, etc.) + `is_partnered` flag | Type 0 (Static) |
| `gold.dim_ethnicity` | `ethnicity_key` | 18 ONS harmonised categories + `ethnicity_broad` grouping (White, Mixed, Asian, Black, Other) | Type 0 (Static) |
| `gold.dim_qualification` | `qualification_key` | Highest educational attainment (Degree, A-Level, GCSE, None) + `education_level` | Type 0 (Static) |
| `gold.dim_employment` | `employment_key` | 15 Economic activity codes (Employed, Self-Employed, Unemployed, Retired, Student, etc.) | Type 0 (Static) |
| `gold.dim_health_category` | `health_key` | General self-rated health: 1=Excellent, 2=Good, 3=Fair, 4=Poor, 5=Very Poor | Type 0 (Static) |
| `gold.dim_loneliness_level` | `loneliness_key` | UCLA Loneliness item: 1=Hardly Ever/Never, 2=Some of the Time, 3=Often | Type 0 (Static) |
| `gold.dim_isolation_level` | `isolation_key` | Social isolation frequency: 1=Hardly Ever/Never, 2=Some of the Time, 3=Often | Type 0 (Static) |
| `gold.dim_ghq_severity` | `ghq_severity_key` | Clinical distress severity: 1=No Distress (0), 2=Low (1-3), 3=Moderate/Caseness (4-6), 4=High (7-12) | Type 0 (Static) |

---

## 4. Fact Table Specification: `gold.loneliness_trends_mart`

### 4.1 Granularity & Keys
- **Primary Key:** `(pidp, wave_number)`
- **Longitudinal Identifier:** `pidp` (Cross-wave unique participant identifier).
- **Temporal Anchor:** `wave_number = 15` (Wave 15 data collection period ~2023-2024).

### 4.2 Measure Categories
1. **Mental Health & Psychometrics:**
   - `ghq_likert_score`: 0 to 36 scale (higher score = greater psychological distress).
   - `ghq_caseness_score`: 0 to 12 binary symptom count (clinical cutoff $\ge 4$ indicates caseness).
   - 12 individual GHQ psychometric symptom items (sleep loss, strain, depression, confidence, happiness, etc.).
   - `sf12_physical` & `sf12_mental`: Continuous validated SF-12 summary scales.
2. **Loneliness & Social Integration:**
   - `loneliness_score` & `loneliness_label`: Frequency of feeling lonely.
   - `isolation_score` & `isolation_label`: Frequency of feeling isolated.
   - `social_with_kids`: Quality social interaction with children.
3. **Well-Being & Life Satisfaction:**
   - 5 domain scores (Health, Income, Housing, Leisure, Overall Life Satisfaction).
   - `life_sat_mean`: Engineered arithmetic mean across available satisfaction domains.
4. **Demographics & Socioeconomics:**
   - `age`, `birth_year`, `net_monthly_income`, `num_children`, `is_urban`, `is_full_time_job`.
5. **Survey Weights:**
   - `weight_individual_lw`: Longitudinal individual interview weight.
   - `weight_self_completion_lw`: Self-completion module longitudinal weight.
   - `weight_cross_sectional_xw`: Cross-sectional representation weight.

---

## 5. Lineage & Physical Separation Rules

```text
[Source CSV: o_indresp.csv] (14,870 lines)
       │
       ▼ (BULK INSERT via vertical tab 0x0b)
[Bronze: bronze.uk_indresp_raw] (14,870 rows)
       │
       ▼ (Column tokenization, negative code cleanup, schema enforcement)
[Silver: silver.ukhls_person_wave] (14,868 participant responses)
       │
       ▼ (Dimensional key mapping, feature engineering, percentile computation)
[Gold: gold.loneliness_trends_mart] (14,868 analysis-ready rows)
       │
       ├──► gold.v_clustering_feature_matrix (N = 14,492 complete profiles)
       ├──► gold.v_association_rule_transactions (N = 14,868 transaction baskets)
       └──► gold.v_loneliness_demographic_summary (173 demographic slices)
```

### Scientific Integrity Constraints Enforced:
1. **Zero Cross-Source Contamination:** The UKHLS Gold Mart contains **only** verified UKHLS respondents. No unvalidated cross-source individual joins with Eurobarometer or Nature datasets are permitted.
2. **Reconciliation Guarantee:** 14,868 data rows in Bronze $\to$ 14,868 rows in Silver $\to$ 14,868 rows in Gold Fact table (100% accounting, zero lost records).
3. **Idempotent Deployments:** All population scripts use atomic `DELETE WHERE wave_number = 15` within transactional blocks, ensuring repeatable re-runs.
