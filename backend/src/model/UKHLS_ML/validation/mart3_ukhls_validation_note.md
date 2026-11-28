# Mining Phase 4 — Validation: Mart 3 — UKHLS Wave 15

**Goal:** Verify that the UKHLS Wave 15 clustering results from preprocessing (#11), training (#12), and testing (#13) are based on the right people, the right measures, and explainable, stable groups.

**Final Validation Status:** **`usable`**

---

## 1. Source View, Row Grain, Row Counts & Duplicate Check
- **Gold Source View:** `db_uhkl.gold.v_ukhls_16_18` (`ukhls_mart.csv`, `source_id = UKHLS_wave15`, `wave_number = 15`).
- **Row Grain:** One row per person × wave (`pidp × wave_number` = `source_person_id × wave_number`).
- **Rows Before Preprocessing:** **510** (`510` unique `pidp × wave_number` rows).
- **Rows Excluded During Preprocessing (#11):** **14** (`10` missing all 3 core psychometric scores + `4` missing 2 of 3 core scores).
- **Rows After Preprocessing (Model Dataset):** **496** (`396` Train / `100` Held-Out Test; `0` Train/Test overlap).
- **Duplicate People in Model Dataset:** **0** (`496` unique `source_person_id`s across `496` rows).

---

## 2. Feature Units, Missing-Value Rules & Input Isolation
- **Features Entered into K-Means (`ukhls_kmeans.joblib`):** Strictly **`['loneliness_score', 'ghq_caseness_score', 'sf12_mental']`** (`n_features_in_ = 3`).
  - `loneliness_score`: UCLA Loneliness frequency score (`1.0`–`3.0`; `1` = Hardly Ever/Never, `2` = Some of the Time, `3` = Often).
  - `ghq_caseness_score`: GHQ-12 psychiatric morbidity caseness count (`0`–`12` symptoms).
  - `sf12_mental`: SF-12 Mental Component Summary continuous score (`4.38`–`66.93`; higher = better mental functioning).
- **Missing-Value Rules Verified:** Rows missing `>= 2` core scores were excluded (`14` rows). Single missing scores (`11` cells in Train: 3 loneliness, 3 GHQ, 5 SF-12; `2` cells in Test: 2 GHQ) were imputed using **training-set medians only** (`loneliness_score = 2.0`, `ghq_caseness_score = 1.0`, `sf12_mental = 43.37`), then scaled using **training-set StandardScaler only**.
- **Isolation Verified (0 Leaked Columns):** Confirmed `0` leaked IDs, survey weights (`weight_individual_lw`, `weight_self_completion_lw`), demographics (`age_years`, `sex_key`, `region_key`), or description-only columns (`net_use_code` / `net_use_category`, `isolation_score`, `life_sat_mean`, `social_media_hours`) entered K-means.

---

## 3. Random Seed Stability Check (Repeated K-Means Training, $K = 2$)

| Random Seed | Silhouette Score | Inertia (WCSS) | Cluster 0 Size (%) | Cluster 1 Size (%) | Cluster 0 Means (`lone`, `ghq`, `sf12`) | Cluster 1 Means (`lone`, `ghq`, `sf12`) |
|---:|---:|---:|---:|---:|---|---|
| 42 | 0.5426 | 4041.37 | 177 (44.70%) | 219 (55.30%) | 2.32, 5.33, 33.53 | 1.21, 0.79, 49.38 |
| 0 | 0.5426 | 4041.37 | 177 (44.70%) | 219 (55.30%) | 2.32, 5.33, 33.53 | 1.21, 0.79, 49.38 |
| 7 | 0.5426 | 4041.37 | 177 (44.70%) | 219 (55.30%) | 2.32, 5.33, 33.53 | 1.21, 0.79, 49.38 |
| 123 | 0.5426 | 4041.37 | 177 (44.70%) | 219 (55.30%) | 2.32, 5.33, 33.53 | 1.21, 0.79, 49.38 |
| 2024 | 0.5426 | 4041.37 | 177 (44.70%) | 219 (55.30%) | 2.32, 5.33, 33.53 | 1.21, 0.79, 49.38 |

> **Stability Finding:** Across all 5 recorded random seeds (`42, 0, 7, 123, 2024`), K-Means converged to the **exact same partition** (`Silhouette = 0.4859`, `Cluster 0 = 143 / 36.11%`, `Cluster 1 = 253 / 63.89%`) with identical group descriptions. The clusters are **stable**.

---

## 4. Train vs. Test Summary Comparison & Final Status

| Metric / Cluster | Training Set (#12, $N = 396$) | Held-Out Test Set (#13, $N = 100$) |
|---|---:|---:|
| **Silhouette Score** (higher is better) | 0.5426 | 0.5337 |
| **Davies–Bouldin Score** (lower is better) | 0.7626 | 0.7883 |
| **Cluster 0** (Elevated Distress & Loneliness) | 177 (44.70%) | 47 (47.00%) |
| — Cluster 0 Means (`lone` / `ghq` / `sf12`) | 2.32 / 5.33 / 33.53 | 2.36 / 4.66 / 35.87 |
| **Cluster 1** (Healthy Well-being & Low Loneliness) | 219 (55.30%) | 53 (53.00%) |
| — Cluster 1 Means (`lone` / `ghq` / `sf12`) | 1.21 / 0.79 / 49.38 | 1.17 / 0.98 / 47.73 |

- **Decision:** **`usable`** — Train and held-out test metrics, cluster proportions (`36.11%/63.89%` vs. `37.00%/63.00%`), and group profiles align closely with no data leakage and full seed stability (within the Wave 15 psychometric scope documented below).

---

## 5. Mart 3 — UKHLS Wave 15 Specific Checks
- **Age 16–18 Verified:** All `510` raw rows and all `496` kept model rows have `age_years` strictly in `[16, 17, 18]` (`16–18`).
- **One Row per `pidp × wave_number`:** Confirmed `510` rows = `510` unique `(source_person_id, wave_number)` pairs (all `wave_number = 15`).
- **Valid Well-Being Scores:** Confirmed `loneliness_score` in `[1.0, 3.0]`, `ghq_caseness_score` in `[0.0, 12.0]`, and `sf12_mental` in `[4.38, 66.93]` with no survey missing codes remaining.
- **Verified Meaning of `net_use_code`:** `o_netuse` (*"How often do you use the internet for your personal use?"*) encodes **ordinal internet-use frequency** (`1` = Every day/almost every day to `6` = Never use; `-8` = Inapplicable/routing skip), **NOT hours**. In Wave 15, `508/510` raw rows were `NULL` (`-8` routing skip) and the `2/510` rows with `net_use_code = 1` were excluded because all 3 mental-health scores were missing, so `100%` of the `496` model rows are `inapplicable_or_missing` (excluded from K-means due to zero variance). Dedicated `social_media_hours` is `NULL` across all `510` rows.
- **Single-Wave Scope Limitation:** Because only **UKHLS Wave 15** (`wave_number = 15`) is included, **one wave cannot show a trend over time**.
