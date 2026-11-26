# Training Note: Mart 3 — UKHLS (`ukhls_kmeans`)

**Model Objective:** Cluster UKHLS Wave 15 adolescents (ages 16–18) based on psychometric mental health and well-being profiles using K-Means clustering.  
**Input Dataset:** `ukhls_features` (`C:\Users\Mohamed\Downloads\preprocessing\ukhls_features.csv`)  
**Output Model:** `ukhls_kmeans.joblib` (scikit-learn `Pipeline`)  
**Folder:** `C:\Users\Mohamed\Downloads\training\`  

---

## 1. Feature List & Selection

| Feature | Type | Source Instrument | Imputation Strategy (Train) | Scaling (Train) |
|---|---|---|---|---|
| `loneliness_score` | Numeric | UCLA Loneliness Frequency (1–3) | Median = **2.0** | Mean = **1.7020**, Std = **0.7050** |
| `ghq_caseness_score` | Numeric | GHQ-12 Caseness Count (0–12) | Median = **1.0** | Mean = **2.8207**, Std = **3.4874** |
| `sf12_mental` | Numeric | SF-12 Mental Component Summary | Median = **43.37** | Mean = **42.2934**, Std = **12.7265** |

### Internet-Use Frequency Limitation (Recorded as Instructed)
> **Limitation Note:** As explicitly instructed (*"If internet-frequency labels are not verified, train without that feature and record this limitation"*), the internet-frequency feature (`net_use_code`) was examined. In UKHLS Wave 15, `o_netuse` was administered only to a selective routing sub-sample and was marked `-8` (Inapplicable / routing skip) for all respondents in the valid 16–18 analytical cohort who completed the self-completion psychometric battery. Because a constant column has zero variance and cannot contribute to distance-based clustering, the model was trained strictly on the three validated psychometric scales.

---

## 2. Train / Test Split Settings
* **Split Ratio:** 80% Training ($N = 396$) / 20% Testing ($N = 100$)
* **Split Seed (`random_state`):** **42**
* **Trace Isolation:** `source_person_id` was kept only to trace rows and was strictly excluded from training features.
* **Test Set Protection:** **Kept 100% untouched until Phase 3.** No imputation, scaling, or clustering predictions were performed on test data.

---

## 3. Hyperparameter Evaluation: K in [2, 3, 4]
Hyperparameters: `n_init = 10`, `max_iter = 300`, `random_state = 42`.

| K Value | Training Silhouette Score | Inertia (WCSS) | Cluster Sizes (Counts) | Cluster Distribution (%) | Evaluation / Decision |
|---|---|---|---|---|---|
| **K = 2** | **0.4859** | **539.31** | **Cluster 0: 143, Cluster 1: 253** | **36.11% / 63.89%** | **SELECTED (Highest Silhouette score, balanced, clinically distinct clusters)** |
| **K = 3** | 0.4321 | 384.2 | Cluster 0: 105, Cluster 1: 168, Cluster 2: 123 | 26.52% / 42.42% / 31.06% | Lower silhouette separation |
| **K = 4** | 0.4322 | 316.75 | Cluster 0: 114, Cluster 1: 167, Cluster 2: 43, Cluster 3: 72 | 28.79% / 42.17% / 10.86% / 18.18% | Lower silhouette, fragments data |

---

## 4. Selected Model ($K = 2$) Cluster Profiles

| Metric | Cluster 0 (N = 143, 36.1%) | Cluster 1 (N = 253, 63.9%) |
|---|---|---|
| **Clinical Profile** | **Elevated Distress & Loneliness** | **Healthy Well-being & Low Loneliness** |
| `loneliness_score` (Mean) | **2.34** ($z = +0.91$) | **1.34** ($z = -0.51$) |
| `ghq_caseness_score` (Mean) | **6.45** ($z = +1.04$) | **0.77** ($z = -0.59$) |
| `sf12_mental` (Mean) | **29.62** ($z = -1.0$) | **49.45** ($z = +0.56$) |

---

## 5. Saved Pipeline & Verification
The final artifact `ukhls_kmeans.joblib` bundles the complete scikit-learn `Pipeline`:
1. `SimpleImputer(strategy='median')` fitted on train
2. `StandardScaler()` fitted on train
3. `KMeans(n_clusters=2, n_init=10, max_iter=300, random_state=42)` fitted on train

This pipeline can directly accept raw input data with feature names `['loneliness_score', 'ghq_caseness_score', 'sf12_mental']` or corresponding 2D arrays and output cluster assignments.
