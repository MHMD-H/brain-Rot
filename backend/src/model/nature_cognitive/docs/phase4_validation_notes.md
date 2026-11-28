# Phase 4 Final Validation & Stability Notes — Mart 4 & Mart 5

> **Scope:** Final quality, leakage, stability, and usability audit for **Mart 4 (`mendeley_kmeans`)** and **Mart 5 (`experiment_kmeans`)** following Phase 1 (#11), Phase 2 (#12), and Phase 3 (#13).

---

## Mart 4 — Mendeley Age 18 (`mendeley_kmeans`)

### 1. Data, Grain & Leakage Audit
- **Gold Source View:** `db_nuture.gold.v_nature_mendeley_memory_task_mart`
- **Row Grain:** 1 row per unique age-18 respondent (source_person_id)
- **Preprocessing:** `SimpleImputer(strategy='median') + Normalizer(norm='l2')`
- **Row Counts:** Before preprocessing = **47** → After preprocessing = **47** (Excluded = **0**; Duplicates = **0**; Train/Test overlap = **0**)
- **Age & Range Checks:** All rows verified age 18 = `True` | All ranges valid = `True` | Missing values in features = **0** (missing scores never filled with 0)
- **Checked Feature Meanings & Units (verified inside saved `.joblib` pipeline):**
  - `social_media_hours`: self-reported daily hours (0–24; observed 0.0–20.0)
  - `cognitive_reflection_crt_score`: integer count of reflective CRT answers (0–3; observed 0–3)
- **Excluded Feature Notes:**
  - `working_memory_rspan_score`: proportion correct on RSPAN working memory task (0–1; observed 0.13–1.00; excluded from model due to low cross-cluster variance, kept descriptive)
  - `perceived_task_workload_score`: NASA-TLX perceived workload score (tested in Phase 2 and excluded because it caused single-person outlier clusters)
- **Leakage Guard (IDs / Weights / Descriptive Columns):** Verified `leaked_cols = []`. No IDs, weights, or descriptive columns (`gender_label`, `mmi_tier`, `task_motivation_score`, `media_multitasking_score`) entered K-means.

### 2. Train vs. Test Side-by-Side Summary (`seed=42`, `K=2`)
| Metric / Check | Train Split (80%) | Test Split (20%, Untouched) |
|---|---|---|
| People Count | 37 | 10 |
| Nonempty Clusters | 2 | 2 |
| Cluster Sizes | C0: 22 (59.5%), C1: 15 (40.5%) | C0: 5 (50.0%), C1: 5 (50.0%) |
| Silhouette Score *(higher better)* | 0.6607 | 0.5399 |
| Davies–Bouldin *(lower better)* | 0.5440 | 0.5099 |
| Median `social_media_hours` | C0: 4.25 / C1: 2.5 | C0: 5.0 / C1: 3.0 |
| Median `cognitive_reflection_crt_score` | C0: 0.0 / C1: 2.0 | C0: 1.0 / C1: 2.0 |

### 3. Multi-Seed Stability Check (`seeds = [42, 7, 21, 100, 2026]`, `K=2`)
- **Same-split KMeans initialization stability (`seed=42` split):** Minimum ARI vs. seed 42 = **1.0000**.
- **Cross-split + KMeans stability (80/20 split varied across 5 seeds):** Train Silhouette mean = **0.6579** (range **0.6298 – 0.7014**) | Test Silhouette mean = **0.5159** (range **0.4008 – 0.5937**) | Full-collapse seeds (<2 clusters) = **0/5**.

| Seed | Train Sil | Test Sil | Test DB | Train Sizes (Aligned) | Test Sizes (Aligned) |
|---:|---:|---:|---:|---|---|
| 42 | 0.6607 | 0.5399 | 0.5099 | C0:22, C1:15 | C0:5, C1:5 |
| 7 | 0.7014 | 0.4008 | 0.7256 | C0:21, C1:16 | C0:5, C1:5 |
| 21 | 0.6298 | 0.5937 | 0.4658 | C0:19, C1:18 | C0:5, C1:5 |
| 100 | 0.6345 | 0.5484 | 0.5263 | C0:20, C1:17 | C0:6, C1:4 |
| 2026 | 0.6629 | 0.4965 | 0.5838 | C0:19, C1:18 | C0:5, C1:5 |

### 4. Key Limitations
- Small age-18 cohort (**n = 47 total; 37 train / 10 test**) means findings should be treated as exploratory and paired with descriptive statistics.
- `social_media_hours` has a right tail (up to 20 hrs/day); L2 row normalization mitigates outlier leverage by clustering on relative profile direction, while `working_memory_rspan_score` was excluded from model fitting due to near-identical cluster medians (~0.95–0.97).
- **Cross-study boundary:** This observational survey cohort **must never be linked** to the Mart 5 interruption experiment.

### 5. Final Decision
- **Decision:** **USE (exploratory — with small-sample caveat)**
- **Rationale:** With L2 normalization and pruning low-variance RSPAN, K=2 achieves strong separation on both train (Silhouette=0.6607) and held-out test (Silhouette=0.5399, Davies–Bouldin=0.5099, balanced 2/2 nonempty clusters). Same-split KMeans initialization is completely stable (min ARI=1.0000), and across 5 split seeds test Silhouette averages 0.5159 (range 0.4008–0.5937) with zero full-collapse seeds. Keep small-sample (n=47) exploratory framing and never link to Mart 5.

---

## Mart 5 — Interruption Experiment (`experiment_kmeans`)

### 1. Data, Grain & Leakage Audit
- **Gold Source View:** `db_nuture.gold.v_nature_interruption_paired`
- **Row Grain:** 1 row per unique participant after pivoting LD and PM tasks (source_participant_id)
- **Preprocessing:** `SimpleImputer(strategy='median') + Normalizer(norm='l2') + PCA(n_components=2)`
- **Row Counts:** Raw task rows = **120** across **60** unique participants → After pivoting LD & PM into 1 row/person = **60** participants (Excluded = **0**; Duplicates = **0**; Train/Test overlap = **0**)
- **Complete Pre/Post Pairs:** Verified every participant has complete `pre/post` measurements for both `LD` and `PM` = `True` | Missing values in features = **0** (no invented results).
- **Checked Feature Meanings & Units (verified inside saved `.joblib` pipeline):**
  - `ld_accuracy_delta`: post_accuracy - pre_accuracy on Lexical Decision task (proportion points, -1 to +1)
  - `ld_mean_rt_delta_seconds`: post_mean_rt - pre_mean_rt on Lexical Decision task (seconds; negative = faster)
  - `pm_accuracy_delta`: post_accuracy - pre_accuracy on Prospective Memory task (proportion points, -1 to +1)
  - `pm_mean_rt_delta_seconds`: post_mean_rt - pre_mean_rt on Prospective Memory task (seconds; negative = faster)
- **Leakage Guard (IDs / Weights / Descriptive Columns):** Verified `leaked_cols = []`. `interrupt_group` was strictly excluded from training and reserved for post-hoc cluster description only.

### 2. Train vs. Test Side-by-Side Summary (`seed=42`, `K=3`)
| Metric / Check | Train Split (80%) | Test Split (20%, Untouched) |
|---|---|---|
| People Count | 48 | 12 |
| Nonempty Clusters | 3 | 3 |
| Cluster Sizes | C0: 21 (43.8%), C1: 14 (29.2%), C2: 13 (27.1%) | C0: 9 (75.0%), C1: 1 (8.3%), C2: 2 (16.7%) |
| Silhouette Score *(higher better)* | 0.6122 | 0.6160 |
| Davies–Bouldin *(lower better)* | 0.5607 | 0.3526 |
| Median `ld_accuracy_delta` | C0: 0.0 / C1: 0.0 / C2: 0.006 | C0: 0.012 / C1: -0.019 / C2: -0.016 |
| Median `ld_mean_rt_delta_seconds` | C0: -0.026 / C1: -0.05 / C2: -0.006 | C0: -0.003 / C1: -0.095 / C2: 0.018 |
| Median `pm_accuracy_delta` | C0: 0.071 / C1: -0.429 / C2: 0.071 | C0: 0.071 / C1: -0.077 / C2: 0.036 |
| Median `pm_mean_rt_delta_seconds` | C0: -0.135 / C1: -0.115 / C2: 0.077 | C0: -0.126 / C1: -0.033 / C2: 0.251 |

### 3. Multi-Seed Stability Check (`seeds = [42, 7, 21, 100, 2026]`, `K=3`)
- **Same-split KMeans initialization stability (`seed=42` split):** Minimum ARI vs. seed 42 = **1.0000**.
- **Cross-split + KMeans stability (80/20 split varied across 5 seeds):** Train Silhouette mean = **0.6380** (range **0.6122 – 0.6690**) | Test Silhouette mean = **0.5991** (range **0.5492 – 0.6398**) | Full-collapse seeds (<2 clusters) = **0/5**.

| Seed | Train Sil | Test Sil | Test DB | Train Sizes (Aligned) | Test Sizes (Aligned) |
|---:|---:|---:|---:|---|---|
| 42 | 0.6122 | 0.6160 | 0.3526 | C0:14, C1:21, C2:13 | C0:1, C1:9, C2:2 |
| 7 | 0.6203 | 0.6398 | 0.5024 | C0:10, C1:25, C2:13 | C0:5, C1:5, C2:2 |
| 21 | 0.6435 | 0.6352 | 0.5110 | C0:10, C1:27, C2:11 | C0:6, C1:2, C2:4 |
| 100 | 0.6452 | 0.5492 | 0.5104 | C0:13, C1:23, C2:12 | C0:2, C1:7, C2:3 |
| 2026 | 0.6690 | 0.5552 | 0.5807 | C0:12, C1:25, C2:11 | C0:4, C1:4, C2:4 |

### 4. Key Limitations
- **Age is undocumented:** `age_years` is **100.0% NULL** in the Gold view; this dataset cannot be claimed to represent ages 16–18.
- **Condition meaning:** `interrupt_group` (`rest`, `tiktok`, `youtube`, `twitter`, 15 each) is a **randomly assigned experimental condition**, NOT a participant's preferred or habitual app.
- **Small held-out sample:** With **60 participants** total (48 train / 12 test) and `K=3`, individual held-out clusters can contain only 1–2 participants, so cluster interpretations should remain exploratory alongside paired pre/post descriptive summaries.
- **Cross-study boundary:** Do not link experiment participants to Mart 4 Mendeley respondents.

### 5. Final Decision
- **Decision:** **USE (exploratory — with small-sample caveat)**
- **Rationale:** Retaining all 4 LD/PM task delta features with L2 normalization + PCA(2), K=3 achieves strong separation on both train (Silhouette=0.6122) and held-out test (Silhouette=0.6160, Davies–Bouldin=0.3526) with all 3/3 clusters populated on the official seed=42 split. Same-split KMeans initialization stability is high (min ARI=1.0000), and across 5 split seeds test Silhouette averages 0.5991 (range 0.5492–0.6398) with zero full-collapse seeds. Because total n=60 (n_test=12), pair clusters with paired pre/post descriptive summaries by condition.
