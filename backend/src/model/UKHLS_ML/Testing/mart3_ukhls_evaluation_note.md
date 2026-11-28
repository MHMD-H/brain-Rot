# Evaluation Report: Mart 3 — UKHLS (`ukhls_kmeans`)

**Goal:** Test the saved `ukhls_kmeans` model from #12 on **held-out people not seen during training** (`ukhls_features_test.csv`, $N = 100$), without refitting the imputer, scaler, encoder, or K-means on test rows.

---

## 1. Test Split Isolation & No-Refit Verification
- **Training People ($N$):** 396
- **Held-Out Test People ($N$):** 100
- **Train / Test Person ID Overlap (`source_person_id`):** 0 (0% overlap)
- **Preprocessing & Model Applied Without Refitting:** Loaded pre-fitted `SimpleImputer(strategy='median')`, `QuantileTransformer(output_distribution='normal')`, and `KMeans(n_clusters=2)` directly from `ukhls_kmeans.joblib` (and pre-fitted `OneHotEncoder` from Phase 1). No parameters were re-estimated on test rows.

---

## 2. Clustering Metrics on Held-Out Test Set
- **Nonempty Clusters Produced:** 2 (Cluster 0 and Cluster 1 are both nonempty, so Silhouette and Davies–Bouldin are applicable)
- **Silhouette Score (higher is better):** **0.5337** — indicates held-out respondents are well matched to their assigned cluster and separated from the opposite cluster.
- **Davies–Bouldin Score (lower is better):** **0.7883** — indicates compact, separated clusters on unseen people.
- *Note:* K-means has no known class labels, so classification accuracy and F1 are not used.

---

## 3. Cluster Sizes & Typical Feature Values (Original Units)

| Cluster | People ($n$) | Percentage (%) | `loneliness_score` (1–3) Mean (Median) | `ghq_caseness_score` (0–12) Mean (Median) | `sf12_mental` (0–100) Mean (Median) |
|---|---:|---:|---:|---:|---:|
| **Cluster 0** | 47 | 47.00% | 2.36 (2.00) | 4.66 (4.00) | 35.87 (37.16) |
| **Cluster 1** | 53 | 53.00% | 1.17 (1.00) | 0.98 (0.00) | 47.73 (49.04) |

---

## 4. Verified Internet-Use-Frequency Patterns (Not Reported as Hours)

In UKHLS Wave 15, the internet-use frequency item (`o_netuse`, coded `1` = Every day/almost every day through `6` = Never use, and `-8` = Inapplicable/routing skip) represents an **ordinal/categorical usage frequency** and is **not reported as hours**.

| `net_use_category` | Cluster 0 ($n = 47$) | Cluster 1 ($n = 53$) | Total Test ($N = 100$) |
|---|---:|---:|---:|
| `daily` | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| `several_times_week` | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| `several_times_month` | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| `once_month` | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| `less_once_month` | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| `never` | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| `inapplicable_or_missing` | 47 (100.0%) | 53 (100.0%) | 100 (100.0%) |

> **Pattern Summary:** Across both held-out clusters, **100% of respondents** (`47/47` in Cluster 0 and `53/53` in Cluster 1) fall under `inapplicable_or_missing` because `o_netuse` was skipped (`-8` Inapplicable $\to$ `NULL`) for all valid 16–18 respondents who completed the Wave 15 self-completion psychometric battery (the 2 raw rows with `net_use_code = 1` had all three psychometric scores missing and were excluded during preprocessing). Consequently, verified internet-use-frequency categories do not differentiate between the two test clusters.
