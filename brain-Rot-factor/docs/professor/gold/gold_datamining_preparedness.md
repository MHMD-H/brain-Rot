# Gold Layer Data Mining Preparedness & Analytical Views

## 1. Executive Summary
The primary goal of the Gold layer in the **Brain Rot Data Warehouse** is to bridge database engineering with machine learning and data mining. Rather than requiring data scientists to repeatedly write complex multi-table joins, feature conversions, or missing-value handlers, the Gold layer exposes **pre-engineered analytical views** tailored for specific data mining algorithms:

1. **Unsupervised Clustering (K-Means, Hierarchical, PCA):** Via `gold.v_clustering_feature_matrix`.
2. **Association Rule Mining (Apriori, FP-Growth):** Via `gold.v_association_rule_transactions`.
3. **Statistical Reporting & Business Intelligence:** Via `gold.v_loneliness_demographic_summary`.

---

## 2. Analytical View 1: `gold.v_clustering_feature_matrix`

### 2.1 Description & Population
- **Purpose:** Full numerical and categorical feature matrix for participant segmentation and behavioral profiling.
- **Filtering:** Includes all participants with complete core psychometric assessments ($N = 14,492$).
- **Features Included:**
  - Continuous metrics: `age`, `net_monthly_income`, `sf12_physical`, `sf12_mental`, `life_sat_mean`.
  - Discrete psychometric scores: `loneliness_score`, `isolation_score`, `general_health_score`, `ghq_likert_score`, `ghq_caseness_score`.
  - 12 individual GHQ psychometric symptom items (concentration, strain, sleep loss, depression, etc.).
  - Conformed demographic descriptors: `sex_label`, `age_band_label`, `life_stage`, `region_name`, `country`, `marital_label`, `ethnicity_broad`, `education_level`, `employment_label`.
  - Survey design weights: `weight_self_completion_lw`, `weight_individual_lw`.

### 2.2 Python Consumption Example (K-Means Clustering)
```python
import pyodbc
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

# Connect to Gold Layer
conn = pyodbc.connect("DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost;DATABASE=BrainRot_DWH;Trusted_Connection=yes;TrustServerCertificate=yes")

query = """
SELECT age, net_monthly_income, general_health_score, 
       ghq_likert_score, loneliness_score, isolation_score, life_sat_mean
FROM gold.v_clustering_feature_matrix
WHERE net_monthly_income IS NOT NULL;
"""
df = pd.read_sql(query, conn)

# Standardize and Fit K-Means
scaler = StandardScaler()
X_scaled = scaler.fit_transform(df)
kmeans = KMeans(n_clusters=4, random_state=42).fit(X_scaled)
df['cluster'] = kmeans.labels_
print(df.groupby('cluster').mean())
```

---

## 3. Analytical View 2: `gold.v_association_rule_transactions`

### 3.1 Description & Format
- **Purpose:** Formats participant profiles into discrete "market baskets" of co-occurring attributes for Association Rule Mining.
- **Population:** All $14,868$ participants.
- **Transaction String Format (`transaction_basket`):**
  A comma-separated string of active attributes, for example:
  ```text
  pidp 22445: Lonely, Socially_Isolated, Psychologically_Distressed, Good_Health, Female, Mid Adult
  pidp 76165: Not_Lonely, Not_Isolated, No_Distress, Good_Health, Female, Mid Adult
  ```

### 3.2 Python Consumption Example (Apriori Algorithm)
```python
import pyodbc
import pandas as pd
from mlxtend.preprocessing import TransactionEncoder
from mlxtend.frequent_patterns import apriori, association_rules

conn = pyodbc.connect("DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost;DATABASE=BrainRot_DWH;Trusted_Connection=yes;TrustServerCertificate=yes")
query = "SELECT transaction_basket FROM gold.v_association_rule_transactions"
df = pd.read_sql(query, conn)

# Tokenize baskets
transactions = [basket.split(", ") for basket in df['transaction_basket']]

te = TransactionEncoder()
te_ary = te.fit(transactions).transform(transactions)
df_trans = pd.DataFrame(te_ary, columns=te.columns_)

frequent_itemsets = apriori(df_trans, min_support=0.05, use_colnames=True)
rules = association_rules(frequent_itemsets, metric="lift", min_threshold=1.2)
print(rules[['antecedents', 'consequents', 'support', 'confidence', 'lift']].head(10))
```

---

## 4. Analytical View 3: `gold.v_loneliness_demographic_summary`

### 4.1 Description & Purpose
- **Purpose:** Pre-aggregated statistical summary table designed for Power BI dashboards, Tableau, and cross-study comparison tables.
- **Stratification:** Aggregated across $173$ distinct demographic cohorts defined by `age_band_label` $\times$ `sex_label` $\times$ `region_name`.
- **Metrics Delivered:**
  - `total_sample_size`: Unweighted cohort head count.
  - `pct_lonely_unweighted` vs `pct_lonely_weighted`: Prevalence of loneliness (accounting for survey non-response and attrition).
  - `pct_isolated_unweighted` vs `pct_isolated_weighted`: Prevalence of social isolation.
  - `pct_distressed_unweighted` vs `pct_distressed_weighted`: Clinical psychological distress prevalence ($\text{GHQ-12} \ge 4$).
  - Mean continuous measures: `avg_ghq_likert`, `avg_life_satisfaction`, `avg_monthly_income`.

### 4.2 SQL Verification Query
```sql
SELECT TOP 5
    age_band_label, sex_label, region_name, total_sample_size,
    pct_lonely_weighted, pct_distressed_weighted, avg_life_satisfaction
FROM gold.v_loneliness_demographic_summary
ORDER BY total_sample_size DESC;
```
