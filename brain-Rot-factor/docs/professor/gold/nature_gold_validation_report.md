# Nature Cognitive Dataset — Gold Layer Star Schema, Analytical Marts & Validation Report

> **Historical run record:** `[brain rot]` and its `podcast`/`no` groups describe an older snapshot. They do not validate the current `db_nuture` paired view and reported groups. The underlying [validator](../../../sql/gold/nuture_data/003_validate_nature_gold.sql) needs a dated current result.

**Database:** `[brain rot]`  
**Schema:** `gold`  
**Source Name:** `Nature_Cognitive`  
**Status:** COMPLETE — All 8 Star Schema & Analytical Mart Checks Passed (`PASS`)  

## 1. Gold Dimensional Model Architecture (Star Schema & Analytical Marts)

Following the warehouse design principles and the project rule keeping independent studies separate at the participant level while performing cross-study comparisons at the aggregated-results level, the Gold layer comprises 3 Dimension tables, 2 Fact tables, and 2 Aggregated Analytical Marts:

| Gold Table Name | Table Role | Grain / Description | Expected Rows | Actual Rows | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gold.dim_nature_participant` | `DIMENSION` | 1 row per experimental participant (`participant_sk`, `folder_id`), enriched with `suq_usage_tier` (`Low`/`Moderate`/`High`), `bsmars_risk_tier`, and task completion status. | 60 | 60 | `MATCH` |
| `gold.dim_nature_task_phase` | `DIMENSION` | 1 row per task (`LD` = Lexical Decision, `PM` = Prospective Memory) and measurement phase (`train`, `pre`, `post`) with `task_phase_sk`. | 6 | 6 | `MATCH` |
| `gold.dim_nature_mendeley_respondent` | `DIMENSION` | 1 row per domain-validated Mendeley respondent (`respondent_sk`, `participant_id`), enriched with `age_group` and `mmi_tier` (`Low_MMI`/`Moderate_MMI`/`High_MMI`). | 306 | 306 | `MATCH` |
| `gold.fact_nature_task_performance` | `FACT` | 1 row per participant x task x evaluated phase (`pre`/`post`), linking accuracy, DDM parameters (`drift_rate`, `diffusion_noise`, `decision_bound`, `non_decision_time_sec`), and aggregated trial-level reaction time metrics (`total_trials_count`, `responded_trials_count`, `timeout_trials_count`, `correct_trials_count`, `mean_rt_seconds`, `mean_rt_milliseconds`, `sd_rt_seconds`). | 240 | 240 | `MATCH` |
| `gold.fact_nature_mendeley_cognition` | `FACT` | 1 row per validated Mendeley respondent linking daily media hours (`social_media_hours`, `tv_hours`, `video_games_hours`, `total_daily_media_hours`), `mmi_score`, `dass_score`, `crt_reflective_score`, `rspan_score`, `n_tlx_av_score`, and `motivation_score`. | 306 | 306 | `MATCH` |
| `gold.mart_nature_interruption_impact` | `MART` | Aggregated pre-vs-post interruption impact across the 4 experimental groups (`twitter`, `podcast`, `rest`, `no`) and 2 cognitive tasks (`LD`, `PM`). | 8 | 8 | `MATCH` |
| `gold.mart_nature_cohort_comparison_summary` | `MART` | Cross-study comparison at the aggregated-results level across smartphone usage tiers (`Low`/`Moderate`/`High` SUQ) and media multitasking tiers (`Low`/`Moderate`/`High` MMI). | 6 | 6 | `MATCH` |

## 2. Gold Layer Automated Quality Check Results

Executing `gold.validate_nature_gold` verified `0` violations across all 8 Star Schema and Analytical Mart quality checks:

| Check ID | Gold Quality Check Name | Target Gold Table | Violations | Status |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Duplicate `folder_id` or `participant_sk` in Participant Dimension | `gold.dim_nature_participant` | 0 | `PASS` |
| 2 | Orphan Task Fact Rows Missing Participant or Phase Dimension Key | `gold.fact_nature_task_performance` | 0 | `PASS` |
| 3 | Orphan Mendeley Fact Rows Missing Respondent Dimension Key | `gold.fact_nature_mendeley_cognition` | 0 | `PASS` |
| 4 | Pre/Post Trial Count Mismatch Between Gold Fact and Silver Trials (`20,879` trials) | `gold.fact_nature_task_performance` | 0 | `PASS` |
| 5 | Invalid or `NULL` Accuracy, Drift Rate, or Mean RT in Task Fact | `gold.fact_nature_task_performance` | 0 | `PASS` |
| 6 | Out-of-Range `RSPAN` (`>1.0`) or `N_TLX_Av` (`>100.0`) in Mendeley Gold Fact | `gold.fact_nature_mendeley_cognition` | 0 | `PASS` |
| 7 | Incomplete Interruption Impact Mart Rows (Expected 8 Group x Task Rows) | `gold.mart_nature_interruption_impact` | 0 | `PASS` |
| 8 | Incomplete Cross-Cohort Summary Mart Rows (Expected 6 Tier Rows) | `gold.mart_nature_cohort_comparison_summary` | 0 | `PASS` |
