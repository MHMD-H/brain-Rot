# Phase 4 Final Validation & Stability Notes — Mart 4 & Mart 5

> **Scope:** Final quality, leakage, stability, and usability audit for **Mart 4 (`mendeley_kmeans`)** and **Mart 5 (`experiment_kmeans`)** following Phase 1 (#11), Phase 2 (#12), and Phase 3 (#13).

---

## Mart 4 — Mendeley Age 18 (`mendeley_kmeans`)

### 1. Data, Grain & Leakage Audit
- **Gold Source View:** `db_nuture.gold.v_nature_mendeley_memory_task_mart`
- **Row Grain:** 1 row per unique age-18 respondent (source_person_id)
- **Row Counts:** Before preprocessing = **47** → After preprocessing = **47** (Excluded = **0**; Duplicates = **0**; Train/Test overlap = **0**)
- **Age & Range Checks:** All rows verified age 18 = `True` | All ranges valid = `True` | Missing values in features = **0** (missing scores never filled with 0)
- **Checked Feature Meanings & Units (verified inside saved `.joblib` pipeline):**
  - `social_media_hours`: self-reported daily hours (0–24; observed 0.0–20.0)
  - `working_memory_rspan_score`: proportion correct on RSPAN working memory task (0–1; observed 0.13–1.00)
  - `cognitive_reflection_crt_score`: integer count of reflective CRT answers (0–3; observed 0–3)
- **Leakage Guard (IDs / Weights / Descriptive Columns):** Verified `leaked_cols = []`. No IDs, weights, or descriptive columns (`gender_label`, `mmi_tier`, `task_motivation_score`, `media_multitasking_score`) entered K-means. NASA-TLX (`perceived_task_workload_score`) was tested in Phase 2 and excluded because it lowered Silhouette from 0.3706 to 0.2629.

### 2. Train vs. Test Side-by-Side Summary (`seed=42`, `K=2`)
| Metric / Check | Train Split (80%) | Test Split (20%, Untouched) |
|---|---|---|
| People Count | 37 | 10 |
| Nonempty Clusters | 2 | 2 |
| Cluster Sizes | C0: 17 (45.9%), C1: 20 (54.1%) | C0: 4 (40.0%), C1: 6 (60.0%) |
| Silhouette Score *(higher better)* | 0.3706 | 0.0996 |
| Davies–Bouldin *(lower better)* | 1.1618 | 1.7843 |
| Median `social_media_hours` | C0: 3.0 / C1: 4.0 | C0: 4.0 / C1: 4.5 |
| Median `working_memory_rspan_score` | C0: 0.96 / C1: 0.95 | C0: 0.97 / C1: 0.965 |
| Median `cognitive_reflection_crt_score` | C0: 2.0 / C1: 0.0 | C0: 2.5 / C1: 1.0 |

### 3. Multi-Seed Stability Check (`seeds = [42, 7, 21, 100, 2026]`, `K=2`)
- **Same-split KMeans initialization stability (`seed=42` split):** Minimum ARI vs. seed 42 = **1.0000** (initialization itself is consistent on the same 37 rows).
- **Cross-split + KMeans stability (80/20 split varied across 5 seeds):** Train Silhouette range = **0.3515 – 0.6961** | Test Silhouette range = **0.0996 – 0.5441** | Test collapse seeds = **1/5**.

| Seed | Train Sil | Test Sil | Test DB | Train Sizes (Aligned) | Test Sizes (Aligned) |
|---:|---:|---:|---:|---|---|
| 42 | 0.3706 | 0.0996 | 1.7843 | C0:20, C1:17 | C0:6, C1:4 |
| 7 | 0.4133 | 0.2334 | 1.4576 | C0:22, C1:15 | C0:3, C1:7 |
| 21 | 0.3515 | 0.5441 | 0.5827 | C0:20, C1:17 | C0:5, C1:5 |
| 100 | 0.3696 | 0.4108 | 0.8487 | C0:20, C1:17 | C0:5, C1:5 |
| 2026 | 0.6961 | N/A | N/A | C0:36, C1:1 | C0:10, C1:0 |

### 4. Key Limitations
- Very small age-18 cohort (**n = 47 total; 37 train / 10 test**) cannot support stable, generalizable K-means clustering.
- `social_media_hours` has a skewed right tail (up to 20 hrs/day) and `working_memory_rspan_score` is tightly compressed near 0.96–1.00 for most respondents, leaving clusters driven largely by discrete CRT scores (0–3).
- **Cross-study boundary:** This observational survey cohort **must never be linked** to the Mart 5 interruption experiment.

### 5. Final Decision
- **Decision:** **DO NOT USE AS STABLE CLUSTERS — DESCRIPTIVE ANALYSIS ONLY**
- **Rationale:** Although KMeans initialization on the fixed train split is deterministic (min ARI=1.00) and train Silhouette is moderate (0.3706), held-out test separation drops sharply to Silhouette=0.0996 (Davies–Bouldin=1.7843) on only n=10 respondents, and multi-seed split Silhouette varies from 0.0996 to 0.5441 (with test collapse in 1/5 seeds). With only 47 total age-18 respondents, K-means groups are too fragile to report as stable behavioral clusters; keep descriptive summaries of social-media hours, RSPAN, and CRT instead, and never link this cohort to Mart 5.

---

## Mart 5 — Interruption Experiment (`experiment_kmeans`)

### 1. Data, Grain & Leakage Audit
- **Gold Source View:** `db_nuture.gold.v_nature_interruption_paired`
- **Row Grain:** 1 row per unique participant after pivoting LD and PM tasks (source_participant_id)
- **Row Counts:** Raw task rows = **120** across **60** unique participants → After pivoting LD & PM into 1 row/person = **60** participants (Excluded = **0**; Duplicates = **0**; Train/Test overlap = **0**)
- **Complete Pre/Post Pairs:** Verified every participant has complete `pre/post` measurements for both `LD` and `PM` = `True` | Missing values in features = **0** (no invented results).
- **Checked Feature Meanings & Units (verified inside saved `.joblib` pipeline):**
  - `ld_accuracy_delta`: post_accuracy - pre_accuracy on Lexical Decision task (proportion points, -1 to +1)
  - `ld_mean_rt_delta_seconds`: post_mean_rt - pre_mean_rt on Lexical Decision task (seconds; negative = faster)
  - `pm_accuracy_delta`: post_accuracy - pre_accuracy on Prospective Memory task (proportion points, -1 to +1)
  - `pm_mean_rt_delta_seconds`: post_mean_rt - pre_mean_rt on Prospective Memory task (seconds; negative = faster)
- **Leakage Guard (IDs / Weights / Descriptive Columns):** Verified `leaked_cols = []`. `interrupt_group` was strictly excluded from training and reserved for post-hoc cluster description only.

### 2. Train vs. Test Side-by-Side Summary (`seed=42`, `K=2`)
| Metric / Check | Train Split (80%) | Test Split (20%, Untouched) |
|---|---|---|
| People Count | 48 | 12 |
| Nonempty Clusters | 2 | 1 |
| Cluster Sizes | C0: 35 (72.9%), C1: 13 (27.1%) | C0: 12 (100.0%), C1: 0 (0.0%) |
| Silhouette Score *(higher better)* | 0.3036 | N/A |
| Davies–Bouldin *(lower better)* | 1.3391 | N/A |
| Median `ld_accuracy_delta` | C0: 0.0 / C1: 0.0 | C0: -0.003 / C1: empty |
| Median `ld_mean_rt_delta_seconds` | C0: -0.023 / C1: -0.047 | C0: -0.009 / C1: empty |
| Median `pm_accuracy_delta` | C0: 0.071 / C1: -0.429 | C0: 0.071 / C1: empty |
| Median `pm_mean_rt_delta_seconds` | C0: -0.075 / C1: -0.148 | C0: -0.109 / C1: empty |

### 3. Multi-Seed Stability Check (`seeds = [42, 7, 21, 100, 2026]`, `K=2`)
- **Same-split KMeans initialization stability (`seed=42` split):** Minimum ARI vs. seed 42 = **0.9141**.
- **Cross-split + KMeans stability (80/20 split varied across 5 seeds):** Train Silhouette range = **0.2799 – 0.4003** | Test Silhouette range (where applicable) = **0.2263 – 0.4635** | Test collapse seeds (<2 clusters) = **1/5**.

| Seed | Train Sil | Test Sil | Test DB | Train Sizes (Aligned) | Test Sizes (Aligned) |
|---:|---:|---:|---:|---|---|
| 42 | 0.3036 | N/A | N/A | C0:13, C1:35 | C0:0, C1:12 |
| 7 | 0.3656 | 0.2263 | 1.2558 | C0:9, C1:39 | C0:4, C1:8 |
| 21 | 0.4003 | 0.3722 | 1.0033 | C0:7, C1:41 | C0:6, C1:6 |
| 100 | 0.2799 | 0.4635 | 0.9724 | C0:11, C1:37 | C0:2, C1:10 |
| 2026 | 0.2943 | 0.3076 | 1.2643 | C0:10, C1:38 | C0:3, C1:9 |

### 4. Key Limitations
- **Age is undocumented:** `age_years` is **100.0% NULL** in the Gold view; this dataset cannot be claimed to represent ages 16–18.
- **Condition meaning:** `interrupt_group` (`rest`, `tiktok`, `youtube`, `twitter`, 15 each) is a **randomly assigned experimental condition**, NOT a participant's preferred or habitual app.
- **Small sample & cluster collapse:** With only **60 participants** (48 train / 12 test), the minority cluster does not reliably appear in held-out splits (collapsing to 1 cluster on the official seed=42 test split).
- **Cross-study boundary:** Do not link experiment participants to Mart 4 Mendeley respondents.

### 5. Final Decision
- **Decision:** **DO NOT USE AS STABLE CLUSTERS — DESCRIPTIVE ANALYSIS ONLY**
- **Rationale:** On the official seed=42 split, train K=2 gives Silhouette=0.3036 (sizes 35 vs 13), but all 12 held-out test participants collapsed into a single cluster (Cluster 0: 12, Cluster 1: 0), making test Silhouette and Davies–Bouldin Not Applicable. Across 5 recorded split seeds, test collapse occurred in 1/5 seeds and train/test metrics shift noticeably across splits (test Silhouette range where applicable: 0.2263 to 0.4635). With only 60 participants total and small noisy task deltas, K-means does not produce reliable generalizable clusters; report paired pre/post descriptive summaries by experimental interruption condition instead.
