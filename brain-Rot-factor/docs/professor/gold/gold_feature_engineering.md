# Gold Layer Feature Engineering Specification: UKHLS Dataset

## 1. Overview
Feature engineering in the Gold layer transforms validated survey responses from `silver.ukhls_person_wave` into mathematically sound, scientifically interpretable, and algorithm-ready features. These features are purpose-built to support the research questions defined in the project master proposal:
- **RQ3:** Social isolation, loneliness patterns, and longitudinal well-being changes.
- **RQ5:** Cross-study analytical synthesis with digital media and cognitive performance.

---

## 2. Engineered Binary Flags (Association Rule Mining & Classification)

Binary indicators ($1/0$) allow seamless integration with Market Basket Analysis (Apriori, FP-Growth) and binary classification models:

| Feature Name | Type | Mathematical Definition / Rule | Scientific Rationale |
|---|---|---|---|
| `flag_lonely` | `BIT` | `loneliness IN (2, 3)` | Identifies individuals experiencing loneliness at least "some of the time" or "often" (UCLA Loneliness measure). |
| `flag_isolated` | `BIT` | `social_isolation IN (2, 3)` | Identifies individuals reporting feelings of social isolation at least "some of the time" or "often". |
| `flag_distressed` | `BIT` | `ghq_caseness_score >= 4` | Official clinical cutoff for the General Health Questionnaire (GHQ-12). Scores $\ge 4$ indicate probable psychiatric morbidity / clinical distress. |
| `flag_poor_health` | `BIT` | `general_health IN (4, 5)` | Identifies individuals who self-rate general health as "Poor" (4) or "Very Poor" (5). |
| `flag_low_income` | `BIT` | `net_monthly_income < P25` (£1,018.34) | Relative poverty proxy: respondent net monthly personal income is in the lowest national quartile ($\le 25\text{th}$ percentile). |
| `flag_young_adult` | `BIT` | `age BETWEEN 16 AND 34` | Demographic focus group for high digital media / screen consumption studies. |
| `flag_elderly` | `BIT` | `age >= 65` | Age demographic with elevated baseline risk for social isolation and bereavement. |
| `flag_lives_alone_proxy` | `BIT` | `marital_status IN (1,3,4,5) AND num_children = 0` | Household vulnerability indicator: unpartnered individual living without dependent children. |
| `flag_economically_inactive` | `BIT` | `employment_status NOT IN (1, 2)` | Identifies participants outside the active paid labor force (retired, student, long-term sick, homemaker). |

---

## 3. Engineered Composite & Derived Continuous Features

### 3.1 Composite Life Satisfaction Mean (`life_sat_mean`)
* **Formula:**
  $$\text{life\_sat\_mean} = \frac{\sum \text{available domain satisfaction scores}}{\text{count of answered domains}}$$
* **Domains Evaluated (1 to 7 Likert scale):**
  1. `life_sat_health`: Satisfaction with health
  2. `life_sat_income`: Satisfaction with household income
  3. `life_sat_housing`: Satisfaction with housing/dwelling
  4. `life_sat_leisure`: Satisfaction with amount of leisure time
  5. `life_sat_overall`: Overall life satisfaction
* **Handling Missingness:** Computes the mean strictly across answered domains; returns `NULL` only if all 5 domains are missing. Range is strictly bounded between $1.00$ and $7.00$.

### 3.2 Dynamic Income Quartile Threshold (`@income_p25`)
* Rather than hardcoding an arbitrary poverty line, the 25th percentile threshold is dynamically computed inside `002_populate_gold_ukhls.sql` using SQL Server's analytical window function:
  ```sql
  PERCENT_RANK() OVER (ORDER BY net_monthly_income) >= 0.25
  ```
* **Empirical Value (Wave 15):** **£1,018.34** net monthly income.

### 3.3 Psychological Distress Severity Bands (`ghq_severity_key`)
Categorizes the 12-item General Health Questionnaire caseness scale ($0-12$) into standardized psychiatric morbidity tiers:
- **0 (Unknown):** Missing or incomplete GHQ response.
- **1 (No Distress):** Caseness score $= 0$ (asymptomatic).
- **2 (Low Distress):** Caseness score $1 - 3$ (sub-clinical symptoms).
- **3 (Moderate Distress / Caseness):** Caseness score $4 - 6$ (clinically significant psychological distress).
- **4 (High Distress):** Caseness score $7 - 12$ (severe psychological distress / anxiety / depression).

---

## 4. Feature Summary & Data Mining Suitability

| Feature | Data Mining Role | Recommended Algorithms |
|---|---|---|
| `ghq_likert_score`, `life_sat_mean`, `age`, `net_monthly_income` | Numerical Clustering Features | K-Means, Hierarchical Clustering, PCA |
| `flag_lonely`, `flag_isolated`, `flag_distressed`, `flag_poor_health` | Categorical Transaction Items | Apriori, FP-Growth (Association Rules) |
| `weight_self_completion_lw`, `weight_individual_lw` | Sampling Weights | Weighted GLM, Survey-weighted Regression |
| `age_group_key`, `sex_key`, `region_key` | Slicing & Stratification Dimensions | Subgroup Analysis, BI Dashboards |
