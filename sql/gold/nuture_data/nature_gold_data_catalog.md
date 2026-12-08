# Data Catalog — Nature Cognitive Dataset (Gold Layer)

> **Current interpretation (28 November 2026):** The five-view delivery uses `db_nuture.gold.v_nature_mendeley_memory_task_mart` and `db_nuture.gold.v_nature_interruption_paired` plus its paired summary. Team-reported counts: 47 valid age-18 Mendeley responses, 240 pre/post rows and 120 participant-task pairs; not independently queried here. Older `podcast`/`no` labels below describe a different snapshot; current reported groups are `rest`, `tiktok`, `twitter`, `youtube`. See [five-view report](../../../docs/AGE_COHORT_INTEGRATION_CATALOG.md#professors-five-view-traceability-report-28-november-2026).

Overview of the separate Mendeley survey and experimental Gold objects (dimensions, facts, and aggregate marts) in database `db_nuture`. Historical counts below require fresh database validation.

---

## 1. gold.dim_nature_participant
- **Purpose:** Stores one record per experimental participant (60 rows) enriched with smartphone usage tiers, social media addiction risk tiers, and task completion indicators.
- **Grain:** 1 row per experimental participant (`participant_sk` / `folder_id`).

| Column Name | Data Type | Key / Role | Description |
| :--- | :--- | :--- | :--- |
| participant_sk | INT | Primary Key (Surrogate) | System-generated surrogate key uniquely identifying each experimental participant. |
| folder_id | INT | Natural Key | Documented participant identifier from the experimental study (101 to 415). |
| interrupt_group | VARCHAR(20) | Attribute | Assigned interruption condition. Recently reported groups: `rest`, `tiktok`, `twitter`, `youtube`; recheck current source distribution. Older snapshot groups appear in the historical source contract. |
| suq_score | DECIMAL(10,4) | Measure Attribute | General Smartphone Use Questionnaire score. |
| suq_usage_tier | VARCHAR(20) | Derived Attribute | Tertile classification of smartphone use (`Low`, `Moderate`, `High`). |
| bsmars_score | DECIMAL(10,4) | Measure Attribute | Bergen Social Media Addiction Scale revised score. |
| bsmars_risk_tier | VARCHAR(20) | Derived Attribute | Tertile classification of social media addiction risk (`Low`, `Moderate`, `High`). |
| meta_cc_score | DECIMAL(10,4) | Subscale Score | MCQ-30 Cognitive Confidence subscale score (higher indicates lower confidence in memory). |
| meta_pos_score | DECIMAL(10,4) | Subscale Score | MCQ-30 Positive Beliefs about Worry subscale score. |
| meta_csc_score | DECIMAL(10,4) | Subscale Score | MCQ-30 Cognitive Self-Consciousness subscale score. |
| meta_neg_score | DECIMAL(10,4) | Subscale Score | MCQ-30 Negative Beliefs about Uncontrollability and Danger subscale score. |
| meta_nc_score | DECIMAL(10,4) | Subscale Score | MCQ-30 Need to Control Thoughts subscale score. |
| meta_total_score | DECIMAL(10,4) | Derived Cognitive Score | Sum of the 5 MCQ-30 metacognitive subscales. |
| engage_score | DECIMAL(10,4) | Measure Attribute | Self-reported task engagement score. |
| completed_ld_task | BIT | Derived Flag | `1` if participant completed both pre and post phases of Lexical Decision task, else `0`. |
| completed_pm_task | BIT | Derived Flag | `1` if participant completed both pre and post phases of Prospective Memory task, else `0`. |
| tasks_completed_count | INT | Derived Count | Total number of cognitive tasks completed by the participant (`1` or `2`). |
| completion_status | VARCHAR(30) | Derived Status | Distinguishes `COMPLETED_ALL_TASKS` vs `COMPLETED_ONE_TASK`. |

---

## 2. gold.dim_nature_task_phase
- **Purpose:** Stores cognitive tasks and experimental measurement phases (6 rows).
- **Grain:** 1 row per task code (`LD`, `PM`) and measurement phase (`train`, `pre`, `post`).

| Column Name | Data Type | Key / Role | Description |
| :--- | :--- | :--- | :--- |
| task_phase_sk | INT | Primary Key (Surrogate) | Surrogate key uniquely identifying a task-by-phase combination. |
| task_code | VARCHAR(10) | Natural Key | Short task identifier (`LD` or `PM`). |
| task_name | VARCHAR(50) | Attribute | Descriptive name (`Lexical Decision` or `Prospective Memory`). |
| measure_phase | VARCHAR(10) | Natural Key | Experimental block phase (`train`, `pre`, `post`). |
| phase_order | INT | Attribute | Chronological sequence of the phase (`1 = train`, `2 = pre`, `3 = post`). |
| is_evaluated_ddm_phase | BIT | Flag | `1` for evaluated pre/post phases modeled with DDM, `0` for training phase. |

---

## 3. gold.dim_nature_mendeley_respondent
- **Purpose:** Stores respondent demographics and media multitasking classifications for the independent Mendeley cohort (306 domain-validated rows).
- **Grain:** 1 row per validated Mendeley survey respondent (`respondent_sk` / `participant_id`).

| Column Name | Data Type | Key / Role | Description |
| :--- | :--- | :--- | :--- |
| respondent_sk | INT | Primary Key (Surrogate) | Surrogate key uniquely identifying each Mendeley survey respondent. |
| participant_id | VARCHAR(50) | Natural Key | Original respondent identifier (numeric ID or Qualtrics `R_*` ID). |
| id_format_type | VARCHAR(20) | Derived Attribute | Identifier format classification (`NUMERIC_ID` vs `QUALTRICS_ID`). |
| age_years | INT | Attribute | Respondent age in years (`NULL` for 1 missing item non-response). |
| age_group | VARCHAR(20) | Derived Attribute | Age bracket (`18-24`, `25-34`, `35+`, or `Unknown`). |
| is_age_missing | BIT | Flag | `1` if age was blank in source survey, else `0`. |
| gender_code | INT | Attribute | Numeric gender code (`1` or `2`). |
| gender_label | VARCHAR(20) | Derived Attribute | Assumed mapping: `1 = Female`, `2 = Male` (code `2` is the larger source group); not verified by the source codebook. |
| mmi_tier | VARCHAR(20) | Derived Attribute | Media Multitasking Index tertile (`Low_MMI`, `Moderate_MMI`, `High_MMI`). |

---

## 4. gold.fact_nature_task_performance
- **Purpose:** Central Star Schema fact table integrating task accuracy, Drift Diffusion Model (DDM) parameters, and aggregated trial-level reaction time metrics (240 rows).
- **Grain:** 1 row per participant (`participant_sk`) x evaluated task phase (`task_phase_sk`).

| Column Name | Data Type | Key / Role | Description |
| :--- | :--- | :--- | :--- |
| task_perf_fact_id | BIGINT | Primary Key | Unique fact row identifier. |
| participant_sk | INT | Foreign Key | References `gold.dim_nature_participant(participant_sk)`. |
| task_phase_sk | INT | Foreign Key | References `gold.dim_nature_task_phase(task_phase_sk)`. |
| folder_id | INT | Degenerate Key | Natural participant identifier for traceability. |
| interrupt_group | VARCHAR(20) | Attribute | Experimental interruption condition. |
| accuracy | DECIMAL(10,6) | Measure | Proportion of correct trials (`0.0` to `1.0`). |
| error_rate | DECIMAL(10,6) | Derived Measure | Proportion of incorrect trials (`1.0 - accuracy`). |
| drift_rate | DECIMAL(12,6) | Measure | DDM drift rate (`v`) measuring cognitive information processing speed. |
| diffusion_noise | DECIMAL(12,6) | Measure | DDM diffusion noise parameter. |
| decision_bound | DECIMAL(12,6) | Measure | DDM decision boundary separation (`a`) measuring response caution. |
| non_decision_time_sec | DECIMAL(12,6) | Measure | DDM non-decision sensorimotor time (`Ter`) in seconds. |
| caution_efficiency_ratio | DECIMAL(12,6) | Derived Measure | Ratio of processing speed to caution (`drift_rate / decision_bound`). |
| total_trials_count | INT | Aggregated Measure | Total trials presented in the session (`80` in pre, `89` in post). |
| responded_trials_count | INT | Aggregated Measure | Number of trials where participant responded before timeout. |
| timeout_trials_count | INT | Aggregated Measure | Number of non-response timeout trials (`is_timeout_missing_rt = 1`). |
| correct_trials_count | INT | Aggregated Measure | Number of correct trial responses in the session. |
| mean_rt_seconds | DECIMAL(12,6) | Aggregated Measure | Mean reaction time in seconds across active responded trials. |
| mean_rt_milliseconds | DECIMAL(12,3) | Aggregated Measure | Mean reaction time in milliseconds across active responded trials. |
| sd_rt_seconds | DECIMAL(12,6) | Aggregated Measure | Standard deviation of reaction time in seconds. |

---

## 5. gold.fact_nature_mendeley_cognition
- **Purpose:** Fact table storing daily media consumption, cognitive reflection, working memory, and cognitive workload measures for the Mendeley cohort (306 rows).
- **Grain:** 1 row per validated respondent (`respondent_sk`).

| Column Name | Data Type | Key / Role | Description |
| :--- | :--- | :--- | :--- |
| mendeley_fact_id | BIGINT | Primary Key | Unique fact row identifier. |
| respondent_sk | INT | Foreign Key | References `gold.dim_nature_mendeley_respondent(respondent_sk)`. |
| participant_id | VARCHAR(50) | Degenerate Key | Natural respondent identifier. |
| social_media_hours | DECIMAL(10,4) | Measure | Daily social media usage in hours. |
| tv_hours | DECIMAL(10,4) | Measure | Daily television/video viewing in hours. |
| video_games_hours | DECIMAL(10,4) | Measure | Daily video gaming in hours (`NULL` for 2 non-response rows). |
| is_videogames_missing | BIT | Flag | `1` if video games hours was blank in source survey. |
| total_daily_media_hours | DECIMAL(10,4) | Derived Measure | Sum of daily social media, TV, and video game hours. |
| mmi_score | DECIMAL(10,4) | Measure | Media Multitasking Index score. |
| dass_score | DECIMAL(10,4) | Measure | Depression, Anxiety, and Stress Scale composite score. |
| crt_intuitive_errors | INT | Measure | Count of intuitive errors on the 3-item Cognitive Reflection Test (`0` to `3`). |
| crt_reflective_score | INT | Derived Measure | Reflective analytical score calculated as `3 - crt_intuitive_errors`. |
| rspan_score | DECIMAL(10,4) | Measure | Reading Span working memory capacity proportion (`0.0` to `1.0`). |
| n_tlx_av_score | DECIMAL(10,4) | Measure | NASA Task Load Index perceived cognitive workload score (`0.0` to `100.0`). |
| motivation_score | DECIMAL(10,4) | Measure | Task motivation score. |

---

## 6. gold.mart_nature_interruption_impact & gold.mart_nature_cohort_comparison_summary
- **Supporting Mendeley memory/task mart:** `gold.v_nature_mendeley_memory_task_mart`, one validated age-18 survey response per `participant_id`. Business question: how are reported daily social-media hours associated with Reading Span working memory, CRT cognitive reflection, and perceived NASA-TLX task workload? Motivation and MMI provide context. Source key: `participant_id`; Gold surrogate keys: `respondent_sk`, `mendeley_fact_id`. Lineage: `mendeley_data.csv.csv` → `bronze.nature_mendeley_raw` → `silver.nature_mendeley_survey` → Gold Mendeley dimension/fact → view. `social_media_hours` maps to `Social media`, `rspan_score` to `RSPAN`, `crt_reflective_score` to `3 - CRT_Intuitive`, `n_tlx_av_score` to `N_TLX_Av`, `motivation_score` to `Motivation`, and `mmi_score` to `MMI`. The local file check expects 47 valid age-18 rows; live SQL count is pending. No task-completion measure or causal estimate is available. Validation: compare `COUNT_BIG(*)` and `COUNT_BIG(DISTINCT source_person_id)` from the view with `gold.v_nature_mendeley_age_18`, then check age and Silver measure domains.
- **gold.mart_nature_interruption_impact (8 rows):** Aggregated pre-vs-post accuracy, drift rate, and reaction time deltas by `interrupt_group` (`rest`, `tiktok`, `youtube`, `twitter` in the local `q.csv`) and `task_code` (`LD`, `PM`). Group means are descriptive; `gold.v_nature_interruption_paired` and `gold.v_nature_interruption_paired_summary` expose participant-level paired deltas and then average across participants.
- **gold.mart_nature_cohort_comparison_summary (6 rows):** Source-labeled aggregate rows for the experiment's SUQ tiers and the independent Mendeley survey's MMI tiers. Metric-name columns identify *different* instruments; numeric scores across these rows must not be pooled or compared as one scale. This is supporting descriptive output, not one of the four business marts.
