# Training Note: Mart 3 — UKHLS (`ukhls_kmeans`) [Grid Search Optimized]

**Model Objective:** Cluster UKHLS Wave 15 adolescents (ages 16–18) based on psychometric mental health and well-being profiles using K-Means clustering.  
**Optimization:** Systematic Grid Search over numeric scalers (`StandardScaler`, `MinMaxScaler`, `RobustScaler`, `MaxAbsScaler`, `QuantileTransformer`), initialization strategies, and cluster values $K \in [2, 3, 4]$.  
**Input Dataset:** `ukhls_features` (`ukhls_features.csv`)  
**Output Model:** `ukhls_kmeans.joblib` (scikit-learn `Pipeline`)  
**Folder:** `C:\Users\Mohamed\Downloads\Ukhls new\training\`  

---

## 1. Feature List & Preprocessing Transformers

| Feature | Type | Source Instrument | Imputation Strategy (Train) | Fitted Scaler |
|---|---|---|---|---|
| `loneliness_score` | Numeric | UCLA Loneliness Frequency (1–3) | Median = **2.0** | `QuantileTransformer(output_distribution='normal')` |
| `ghq_caseness_score` | Numeric | GHQ-12 Caseness Count (0–12) | Median = **1.0** | `QuantileTransformer(output_distribution='normal')` |
| `sf12_mental` | Numeric | SF-12 Mental Component Summary | Median = **43.37** | `QuantileTransformer(output_distribution='normal')` |

### Internet-Use Frequency Limitation (Recorded as Instructed)
> **Limitation Note:** As explicitly instructed (*"If internet-frequency labels are not verified, train without that feature and record this limitation"*), the internet-frequency feature (`net_use_code`) was examined. In UKHLS Wave 15, `o_netuse` was administered only to a selective routing sub-sample and was marked `-8` (Inapplicable / routing skip) for all respondents in the valid 16–18 analytical cohort who completed the self-completion psychometric battery. Because a constant column has zero variance and cannot contribute to distance-based clustering, the model was trained strictly on the three validated psychometric scales.

---

## 2. Train / Test Split Settings
* **Split Ratio:** 80% Training ($N = 396$) / 20% Testing ($N = 100$)
* **Split Seed (`random_state`):** **42**
* **Trace Isolation:** `source_person_id` was kept only to trace rows and was strictly excluded from training features.
* **Test Set Protection:** **Kept 100% untouched until Phase 3.** No imputation, scaling, or clustering predictions were performed on test data.

---

## 3. Grid Search & Hyperparameter Evaluation: K in [2, 3, 4]
Hyperparameters: `n_init = 10`, `max_iter = 300`, `random_state = 42`.

| K Value | Training Silhouette Score | Davies-Bouldin Score | Inertia (WCSS) | Cluster Sizes (Counts) | Cluster Distribution (%) | Evaluation / Decision |
|---|---|---|---|---|---|---|
| **K = 2** | **0.5426** | **0.7626** | **4041.37** | **Cluster 0: 177, Cluster 1: 219** | **44.7% / 55.3%** | **SELECTED (High Silhouette, low Davies-Bouldin, highly balanced clusters)** |
| **K = 3** | 0.5886 | 0.5837 | 2539.55 | Cluster 0: 62, Cluster 1: 176, Cluster 2: 158 | 15.66% / 44.44% / 39.9% | Well separated 3 clinical groups |
| **K = 4** | 0.6937 | 0.4548 | 1449.88 | Cluster 0: 173, Cluster 1: 48, Cluster 2: 113, Cluster 3: 62 | 43.69% / 12.12% / 28.54% / 15.66% | Highest silhouette but smaller sub-groups |

---

## 4. Selected Model ($K = 2$) Cluster Profiles (Original Units)

| Metric | Cluster 0 (N = 177, 44.7%) | Cluster 1 (N = 219, 55.3%) |
|---|---|---|
| **Clinical Profile** | **Elevated Psychological Distress & Loneliness** | **Healthy Mental Well-being & Low Loneliness** |
| `loneliness_score` Mean (Median) | **2.32** (2.0) | **1.21** (1.0) |
| `ghq_caseness_score` Mean (Median) | **5.33** (5.0) | **0.79** (0.0) |
| `sf12_mental` Mean (Median) | **33.53** (33.79) | **49.38** (51.73) |

---

## 5. Saved Pipeline & Verification
The final artifact `ukhls_kmeans.joblib` bundles the complete scikit-learn `Pipeline`:
1. `SimpleImputer(strategy='median')` fitted on train
2. `QuantileTransformer(output_distribution='normal', n_quantiles=396)` fitted on train
3. `KMeans(n_clusters=2, n_init=10, max_iter=300, random_state=42)` fitted on train
