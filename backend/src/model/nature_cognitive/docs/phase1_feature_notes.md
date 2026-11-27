# Phase 1 Feature Preparation Notes — Nature Cognitive Marts (Mart 4 & Mart 5)

> **Scope:** Independent feature datasets for Mart 4 (`mendeley_features`) and Mart 5 (`experiment_features`). The two marts are never combined with `UNION ALL`, retain one row per person, and keep IDs strictly for row traceability (excluded from model features).

---

## Mart 4 — Mendeley Age 18 (`mendeley_features`)
- **Input View:** `db_nuture.gold.v_nature_mendeley_memory_task_mart`
- **Output File:** `data\processed\mendeley_features.csv`
- **Trace IDs (excluded from model):** `source_id, source_person_id, mendeley_fact_id, respondent_sk`
- **Selected Model Features (4 numeric):**
  1. `social_media_hours` (range: 0.00 – 20.00, median: 4.00)
  2. `working_memory_rspan_score` (range: 0.13 – 1.00, median: 0.96)
  3. `cognitive_reflection_crt_score` (range: 0 – 3, median: 1)
  4. `perceived_task_workload_score` — NASA-TLX (range: 14.50 – 94.50, median: 67.50)
- **NASA-TLX Decision:** Included because missingness is **0%** (47/47 complete), all values fall within the valid 0–100 NASA-TLX range, and sample size ($n = 47$) remains completely intact with zero rows lost.
- **Descriptive Columns Kept Aside (excluded from model):** `age_years, gender_label, mmi_tier, task_motivation_score, media_multitasking_score`
- **Missing-Value & Validity Rules:**
  - Any missing or out-of-range required score is excluded and counted; missing test scores are **never** filled with zero.
  - Valid ranges enforced: `age_years == 18`, `social_media_hours` in `[0, 24]`, `working_memory_rspan_score` in `[0, 1]`, `cognitive_reflection_crt_score` in `{0, 1, 2, 3}`, `perceived_task_workload_score` in `[0, 100]`.
  - Note for Phase 2: `social_media_hours` has a right tail (max = 20.0 hrs/day); valid within `[0, 24]`, so kept and monitored during scaling/clustering.
- **Rows Kept / Excluded:**
  - Initial age-18 rows: **47** (unique respondents: **47**)
  - Excluded (missing): **0** | Excluded (invalid range): **0**
  - **Final Age-18 Sample Size Kept:** **47** (duplicate person rows: **0**)
- **Categorical Encoding:** None required (all selected model features are numeric).
- **Numeric Columns Requiring Scaling (Phase 2 post-split only):**
  - `social_media_hours, working_memory_rspan_score, cognitive_reflection_crt_score, perceived_task_workload_score`
  - *Reason:* Different scales (`0–1`, `0–3`, `0–20`, `0–100`); `StandardScaler` must be fit on the **training split only** in Phase 2 and reused on the test split.

---

## Mart 5 — Interruption Experiment (`experiment_features`)
- **Input View:** `db_nuture.gold.v_nature_interruption_paired`
- **Output File:** `data\processed\experiment_features.csv`
- **Trace IDs (excluded from model):** `source_id, source_participant_id`
- **Transformation (One Row per Participant):** Pivoted the two paired task rows (`LD` and `PM`) per participant into a single participant-level row with accuracy change (`post - pre`) and response-time change (`post - pre`) for each task.
- **Selected Model Features (4 numeric):**
  1. `ld_accuracy_delta` (range: -0.0454 – 0.0415, median: 0.0000)
  2. `ld_mean_rt_delta_seconds` (range: -0.4252 – 0.1256, median: -0.0261)
  3. `pm_accuracy_delta` (range: -0.6429 – 0.2308, median: 0.0714)
  4. `pm_mean_rt_delta_seconds` (range: -0.4453 – 0.4437, median: -0.0844)
- **Descriptive Column Kept Aside (excluded from model):** `interrupt_group` (`rest`: 15, `tiktok`: 15, `youtube`: 15, `twitter`: 15) — retained strictly for later cluster description (experimental assignment, **not** a claim about favorite platform).
- **Missing-Value & Validity Rules:**
  - Participants without a complete `pre/post` pair for both required tasks (`LD` and `PM`) or with invalid accuracy (`[0, 1]`) / non-positive RT are excluded and counted. Missing `pre/post` results are **never** invented or imputed.
- **Rows Kept / Excluded:**
  - Initial paired task rows: **120** across **60** unique participants
  - Participants excluded (incomplete `pre/post` pair): **0**
  - **Final Participants Kept:** **60** (one row per participant; duplicate participant rows: **0**)
- **Categorical Encoding:** None required (`interrupt_group` is descriptive only and not used as a model feature).
- **Numeric Columns Requiring Scaling (Phase 2 post-split only):**
  - `ld_accuracy_delta, ld_mean_rt_delta_seconds, pm_accuracy_delta, pm_mean_rt_delta_seconds`
  - *Reason:* Accuracy deltas (proportions) and response-time deltas (seconds) have different units and spreads; `StandardScaler` must be fit on the **training split only** in Phase 2 and reused on the test split.
