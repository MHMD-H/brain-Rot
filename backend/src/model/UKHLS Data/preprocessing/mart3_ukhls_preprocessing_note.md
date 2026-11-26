# Preprocessing Note: Mart 3 — UKHLS Wave 15 (`ukhls_features`)

**Mart Name:** Mart 3 — UKHLS Wave 15 (Adolescent / Youth Cohort, Ages 16–18)  
**Input Source:** `c:\Users\Mohamed\Downloads\New folder\ukhls_mart.csv` (`db_uhkl.gold.v_ukhls_16_18`)  
**Output Dataset:** `ukhls_features` (`ukhls_features.csv`, `ukhls_features_train.csv`, `ukhls_features_test.csv`)  
**Status:** Completed & Validated  

---

## 1. Selected Features & Identifier Isolation

| Feature | Role in Pipeline | Data Type | Theoretical & Observed Range | Description |
|---|---|---|---|---|
| `source_person_id` | **Trace Only** | `int64` | Unique UKHLS `pidp` | Primary key kept strictly for row tracing. **Excluded from model training features** to prevent data leakage. |
| `loneliness_score` | Model Feature (Numeric) | `float64` | $1.0$ to $3.0$ | UCLA Loneliness frequency ($1=\text{Hardly ever/never}, 2=\text{Some of the time}, 3=\text{Often}$). |
| `ghq_caseness_score`| Model Feature (Numeric) | `float64` | $0$ to $12$ | General Health Questionnaire (GHQ-12) psychiatric morbidity count ($\ge 4$ indicates clinical distress). |
| `sf12_mental` | Model Feature (Numeric) | `float64` | $4.38$ to $66.93$ | SF-12 Mental Component Summary continuous score (higher score = better mental functioning). |
| `net_use_code` | Model Feature (Categorical)| `float64` | $1.0$ or $\text{NaN}$ | General internet use frequency code (see confirmed labels below). |
| `age_years` | Demographic Trace | `int64` | $16, 17, 18$ | Respondent chronological age at interview. |
| `sex_key` | Demographic Trace | `int64` | $1=\text{Male}, 2=\text{Female}$ | Biological sex. |
| `region_key` | Demographic Trace | `int64` | $1$ to $12$ | UK Government Office Region. |

---

## 2. Confirmation of Wave-15 Answer Labels for `net_use_code`

* **Source Variable:** `o_netuse` (Wave 15 individual survey response).
* **Question Wording:** *"How often do you use the internet for your personal use?"*
* **Official Understanding Society (UKHLS) Codebook Labels:**
  * `1` = *"Every day / almost every day"*
  * `2` = *"Several times a week"*
  * `3` = *"Several times a month"*
  * `4` = *"Once a month"*
  * `5` = *"Less than once a month"*
  * `6` = *"Never use"*
  * Negative survey missing codes: `-1` (Don't know), `-2` (Refusal), `-7` (Proxy), `-8` (Inapplicable / Routing skip), `-9` (Missing).
* **Wave 15 Instrumentation Note:**
  In Wave 15, the dedicated social media battery (`smuse` hours/day) was rotated out by the survey designers, retaining only `o_netuse`. Furthermore, `o_netuse` was administered only to a small sub-sample, resulting in most Wave 15 respondents receiving a routing skip (`-8` Inapplicable $\to$ `NULL`).
* **Encoding Rule Enforced:**
  As strictly instructed, `net_use_code` was encoded as an **ordinal/categorical frequency**:
  - Code $1.0 \to \text{'daily'}$
  - $\text{NaN} / \text{Missing} \to \text{'inapplicable\_or\_missing'}$
  - **Strict Policy:** It was **NOT converted to hours**, as this measure represents usage frequency, not duration.

---

## 3. Missing-Value Rules & Rows Kept / Excluded

### 3.1 Empirical Missing Value Distribution (N = 510)
Missing values across the three core numeric psychometric scores (`loneliness_score`, `ghq_caseness_score`, `sf12_mental`):

| Missing Core Scores Count | Number of Rows | Percentage | Action Taken |
|---|---|---|---|
| **0 missing (Complete profiles)** | **483 rows** | $94.71\%$ | **Kept** |
| **1 missing score** | **13 rows** | $2.55\%$ | **Kept** (Imputed with training-set median) |
| **2 missing scores** | **4 rows** | $0.78\%$ | **Excluded** |
| **3 missing scores (Missing all)** | **10 rows** | $1.96\%$ | **Excluded** |
| **Total** | **510 rows** | **100.0%** | **496 Kept, 14 Excluded** |

### 3.2 Exclusion Decision
- **Rule Applied:** *"Exclude rows missing several required scores; for a small number of missing numeric values, use the training-set median and record the choice."*
- **Excluded (14 rows, 2.75%):**
  - All 10 respondents who failed to complete all three mental health instruments.
  - All 4 respondents missing two out of three instruments.
  - Both respondents with `net_use_code = 1.0` fell into the "missing all 3 scores" group (they completed only proxy/household questions, not the adult self-completion questionnaire) and were properly excluded.
- **Kept (496 rows, 97.25%):**
  - 483 complete respondents.
  - 13 respondents missing only 1 score (5 missing GHQ, 5 missing SF-12 mental, 3 missing loneliness).

---

## 4. Train / Test Split & Median Imputation (Preventing Data Leakage)

To adhere strictly to sound machine learning methodology:
1. **Split First:** The 496 valid rows were split into **80% Training ($N = 396$)** and **20% Test ($N = 100$)** with `random_state = 42`.
2. **Median Imputation Fitted on Training Set Only:**
   - `loneliness_score` Training Median = **$2.00$**
   - `ghq_caseness_score` Training Median = **$1.00$**
   - `sf12_mental` Training Median = **$43.37$**
3. **Application:** The training medians were used to fill the single missing values in the training set, and subsequently applied to the test set without re-computing medians on test data.

---

## 5. Categorical One-Hot Encoding

* **Input Feature:** `net_use_category`.
* **Encoder:** `OneHotEncoder(categories=[all_expected_categories], sparse_output=False, handle_unknown='ignore')`.
* **Categories Encoded:**
  - `net_use_daily`
  - `net_use_several_times_week`
  - `net_use_several_times_month`
  - `net_use_once_month`
  - `net_use_less_once_month`
  - `net_use_never`
  - `net_use_inapplicable_or_missing`
* **Output:** Fully numeric binary columns suitable for any downstream model.

---

## 6. Numeric Feature Scaling Analysis & Parameters

### 6.1 Scaling Justification
The numeric features exhibit widely disparate ranges and variances:
- `sf12_mental`: Range $[4.38, 66.93]$, Variance $\approx 162.0$.
- `ghq_caseness_score`: Range $[0, 12]$, Variance $\approx 12.1$.
- `loneliness_score`: Range $[1, 3]$, Variance $\approx 0.50$.

Because `sf12_mental` has a variance over 320 times greater than `loneliness_score`, distance-based algorithms (K-Means, KNN) and gradient-regularized models (Ridge, Lasso, Logistic Regression, Neural Networks) would be heavily dominated by `sf12_mental` if unscaled. **StandardScaler ($z = \frac{x - \mu}{\sigma}$)** was fitted on the training set.

### 6.2 Fitted Scaler Parameters (from Training Set)
- **`loneliness_score`:** $\mu = 1.7020$, $\sigma = 0.7050$
- **`ghq_caseness_score`:** $\mu = 2.8207$, $\sigma = 3.4874$
- **`sf12_mental`:** $\mu = 42.2934$, $\sigma = 12.7265$

Scaled columns: `loneliness_score_scaled`, `ghq_caseness_score_scaled`, `sf12_mental_scaled`.

---

## 7. Row Counts, Duplicate Checks, and Final Artifacts

* **Original Sample:** $510$ rows
* **Unique Person IDs (`source_person_id`):** $510$ ($0$ duplicates, verified strictly one row per individual)
* **Final Sample Kept:** $496$ rows
* **Final Files Generated:**
  1. `ukhls_features.csv`: Full preprocessed dataset ($496$ rows, all features + trace IDs).
  2. `ukhls_features_train.csv`: Training split ($396$ rows).
  3. `ukhls_features_test.csv`: Testing split ($100$ rows).
  4. `ukhls_preprocessor.joblib`: Serialized fitted transformers (medians, one-hot encoder, standard scaler).
