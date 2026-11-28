# Nature Cognitive Dataset — Silver Layer Cleaning Rules, Column Mappings & Validation Report

> **Historical run record:** This report embeds an older database name and source snapshot. Retained for cleaning rules and earlier run evidence; its PASS statements are not current-instance validation. See [five-view trace](../../../docs/AGE_COHORT_INTEGRATION_CATALOG.md#professors-five-view-traceability-report-28-november-2026).

**Database:** `[brain rot]`  
**Schema:** `silver`  
**Source Name:** `Nature_Cognitive`  
**Status:** COMPLETE — All Quality Checks Cleared & Ready for Gold Layer  

## 1. Bronze Defects Observed & Silver Rule Table Summary

Per the Silver workflow requirements, all defects observed during Bronze profiling were cataloged in `silver.nature_cleaning_rules` prior to transformation:

| Source Bronze Table | Target Silver Table | Column / Metric | Observed Bronze Defect | Transformation Rule | Invalid / Missing Value Policy |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `bronze.nature_q_raw` | `silver.nature_participant_questionnaire` | `folder_id` & 8 questionnaire subscales | Stored as raw `VARCHAR(50)`; no pre-computed total metacognition score or cross-task completion indicator. | Cast `folder_id` to `INT PRIMARY KEY`, trim/lowercase `interrupt_group`, cast 8 subscales to `DECIMAL(10,4)`, compute derived scores and task completion flags. | Reject row to `silver.nature_rejected_rows` if `folder_id` is `NULL`, non-numeric, or outside subscale bounds. |
| `bronze.nature_acc_raw` + `bronze.nature_ddm_raw` | `silver.nature_task_results` | `folder_id`, `task`, `measure`, `accuracy`, DDM parameters | Stored in two separate `VARCHAR` tables with differing column order (`task` vs `interrupt`). | Join 1-to-1 on `(folder_id, task, measure)` and link to questionnaire strictly via `folder_id` (`FOREIGN KEY`); cast `accuracy` and DDM parameters to `DECIMAL(12,6)`. | Reject orphan participants not in `nature_q_raw` or `accuracy` outside `[0.0, 1.0]` to `silver.nature_rejected_rows`. |
| `bronze.nature_rt_raw` | `silver.nature_trial_records` | `rt`, `success`, `correct` & duplicate trial pair | 103 blank `rt` values when `success = False` (timeout); 1 exact duplicate row combination (`folder_id=110, PM, rest, post, BLAU, rt=0.8054114`). | Preserve trial-level grain; cast `success`/`correct` to `BIT`; cast `rt` to `DECIMAL(12,6)`; flag timeout trials with `is_timeout_missing_rt = 1`. | Keep 103 timeout rows with `rt_seconds = NULL` and `is_timeout_missing_rt = 1`; quarantine the 1 exact duplicate row to `silver.nature_rejected_rows` with reason `DUPLICATE_ROW`. |
| `bronze.nature_mendeley_raw` | `silver.nature_mendeley_survey` | `ID`, `Age`, `VideoGames`, `RSPAN`, `N_TLX_Av` | Mixed ID formats (142 numeric, 179 Qualtrics `R_*`); space in `[Social media]`; 1 blank `Age` (`R_4NvnfR`); 2 blank `VideoGames` (`16832`, `16885`); 1 row with `RSPAN = 1.34 > 1.0` (`16570`); 14 rows with `N_TLX_Av > 100.0`. | Keep Mendeley cohort strictly separate in Silver; classify `id_format_type`; rename `[Social media]` to `social_media_hours`; retain legitimate missing `Age`/`VideoGames` as `NULL` with flags. | Quarantine all 15 out-of-range domain rows (`RSPAN > 1.0` or `N_TLX_Av > 100.0`) into `silver.nature_rejected_rows` with explicit `DOMAIN_OUT_OF_RANGE` reason. |

## 2. Documented Derived Cognitive Scores & Task Completion Logic

Every derived cognitive score and completion indicator required by the Nature Cognitive Dataset rules is calculated deterministically:

1. **`meta_total_score`** (`silver.nature_participant_questionnaire`):  
   `META_CC + META_POS + META_CSC + META_NEG + META_NC` (sum of the 5 Metacognitions Questionnaire subscales).
2. **`ld_accuracy_delta` & `pm_accuracy_delta`** (`silver.nature_participant_questionnaire`):  
   `post_accuracy - pre_accuracy` calculated separately for Lexical Decision (`LD`) and Prospective Memory (`PM`) per participant `folder_id`.
3. **`completed_ld_task`, `completed_pm_task

$reportPath = "C:\Users\ENG_AHMED\source\repos\MHMD-H\brain-Rot\docs\nature_silver_validation_report.md"

$reportContent = @'
# Nature Cognitive Dataset — Silver Layer Cleaning Rules, Column Mappings & Validation Report

**Database:** `[brain rot]`  
**Schema:** `silver`  
**Source Name:** `Nature_Cognitive`  
**Status:** COMPLETE — All Quality Checks Cleared & Ready for Gold Layer  

## 1. Bronze Defects Observed & Silver Rule Table Summary

Per the Silver workflow requirements, all defects observed during Bronze profiling were cataloged in `silver.nature_cleaning_rules` prior to transformation:

| Source Bronze Table | Target Silver Table | Column / Metric | Observed Bronze Defect | Transformation Rule | Invalid / Missing Value Policy |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `bronze.nature_q_raw` | `silver.nature_participant_questionnaire` | `folder_id` & 8 questionnaire subscales | Stored as raw `VARCHAR(50)`; no pre-computed total metacognition score or cross-task completion indicator. | Cast `folder_id` to `INT PRIMARY KEY`, trim/lowercase `interrupt_group`, cast 8 subscales to `DECIMAL(10,4)`, compute derived scores and task completion flags. | Reject row to `silver.nature_rejected_rows` if `folder_id` is `NULL`, non-numeric, or outside subscale bounds. |
| `bronze.nature_acc_raw` + `bronze.nature_ddm_raw` | `silver.nature_task_results` | `folder_id`, `task`, `measure`, `accuracy`, DDM parameters | Stored in two separate `VARCHAR` tables with differing column order (`task` vs `interrupt`). | Join 1-to-1 on `(folder_id, task, measure)` and link to questionnaire strictly via `folder_id` (`FOREIGN KEY`); cast `accuracy` and DDM parameters to `DECIMAL(12,6)`. | Reject orphan participants not in `nature_q_raw` or `accuracy` outside `[0.0, 1.0]` to `silver.nature_rejected_rows`. |
| `bronze.nature_rt_raw` | `silver.nature_trial_records` | `rt`, `success`, `correct` & duplicate trial pair | 103 blank `rt` values when `success = False` (timeout); 1 exact duplicate row combination (`folder_id=110, PM, rest, post, BLAU, rt=0.8054114`). | Preserve trial-level grain; cast `success`/`correct` to `BIT`; cast `rt` to `DECIMAL(12,6)`; flag timeout trials with `is_timeout_missing_rt = 1`. | Keep 103 timeout rows with `rt_seconds = NULL` and `is_timeout_missing_rt = 1`; quarantine the 1 exact duplicate row to `silver.nature_rejected_rows` with reason `DUPLICATE_ROW`. |
| `bronze.nature_mendeley_raw` | `silver.nature_mendeley_survey` | `ID`, `Age`, `VideoGames`, `RSPAN`, `N_TLX_Av` | Mixed ID formats (142 numeric, 179 Qualtrics `R_*`); space in `[Social media]`; 1 blank `Age` (`R_4NvnfR`); 2 blank `VideoGames` (`16832`, `16885`); 1 row with `RSPAN = 1.34 > 1.0` (`16570`); 14 rows with `N_TLX_Av > 100.0`. | Keep Mendeley cohort strictly separate in Silver; classify `id_format_type`; rename `[Social media]` to `social_media_hours`; retain legitimate missing `Age`/`VideoGames` as `NULL` with flags. | Quarantine all 15 out-of-range domain rows (`RSPAN > 1.0` or `N_TLX_Av > 100.0`) into `silver.nature_rejected_rows` with explicit `DOMAIN_OUT_OF_RANGE` reason. |

## 2. Documented Derived Cognitive Scores & Task Completion Logic

Every derived cognitive score and completion indicator required by the Nature Cognitive Dataset rules is calculated deterministically:

1. **`meta_total_score`** (`silver.nature_participant_questionnaire`):  
   `META_CC + META_POS + META_CSC + META_NEG + META_NC` (sum of the 5 Metacognitions Questionnaire subscales).
2. **`ld_accuracy_delta` & `pm_accuracy_delta`** (`silver.nature_participant_questionnaire`):  
   `post_accuracy - pre_accuracy` calculated separately for Lexical Decision (`LD`) and Prospective Memory (`PM`) per participant `folder_id`.
3. **`completed_ld_task`, `completed_pm_task`, `tasks_completed_count` & `completion_status`** (`silver.nature_participant_questionnaire`):  
   Distinguishes participants who completed one task (`COMPLETED_ONE_TASK`) from those who completed every task (`COMPLETED_ALL_TASKS`, 60 of 60 participants completed both `LD` and `PM`).
4. **`error_rate`** (`silver.nature_task_results`):  
   `1.000000 - accuracy`.
5. **`caution_efficiency_ratio`** (`silver.nature_task_results`):  
   `drift_rate / NULLIF(decision_bound, 0)` (information accumulation rate relative to response caution boundary).
6. **`rt_milliseconds`** (`silver.nature_trial_records`):  
   `rt_seconds * 1000.0`.
7. **`total_daily_media_hours`** (`silver.nature_mendeley_survey`):  
   `social_media_hours + tv_hours + COALESCE(video_games_hours, 0.0)`.
8. **`crt_reflective_score`** (`silver.nature_mendeley_survey`):  
   `3 - crt_intuitive_errors` (reflective score on the 3-item Cognitive Reflection Test).

## 3. Bronze-to-Silver Row-Count Reconciliation

Executing `silver.transform_nature_silver` twice inside an explicit transaction produced identical, repeatable results in `silver.transformation_log` where `Bronze Rows Read = Silver Accepted + Rejected + Duplicates`:

| Source Bronze Table | Target Silver Table | Bronze Rows Read | Silver Rows Accepted | Rows Rejected | Duplicate Rows Removed | Total Accounted Rows | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `bronze.nature_q_raw` | `silver.nature_participant_questionnaire` | 60 | 60 | 0 | 0 | 60 | `RECONCILED` |
| `bronze.nature_acc_raw + bronze.nature_ddm_raw` | `silver.nature_task_results` | 240 | 240 | 0 | 0 | 240 | `RECONCILED` |
| `bronze.nature_rt_raw` | `silver.nature_trial_records` | 21,480 | 21,479 | 0 | 1 | 21,480 | `RECONCILED` |
| `bronze.nature_mendeley_raw` | `silver.nature_mendeley_survey` | 321 | 306 | 15 | 0 | 321 | `RECONCILED` |

## 4. Silver Quality Check Results

Executing `silver.validate_nature_silver` confirmed `0` violations (`PASS`) across all 8 automated checks:

| Check ID | Quality Check Name | Target Silver Table | Violations | Status |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Duplicate `folder_id` in Questionnaire | `silver.nature_participant_questionnaire` | 0 | `PASS` |
| 2 | Orphan Task Results without Questionnaire Participant | `silver.nature_task_results` | 0 | `PASS` |
| 3 | Orphan Trial Records without Questionnaire Participant | `silver.nature_trial_records` | 0 | `PASS` |
| 4 | Task Accuracy or Error Rate outside `[0.0, 1.0]` | `silver.nature_task_results` | 0 | `PASS` |
| 5 | Unflagged `NULL` Reaction Time on Active Response Trial | `silver.nature_trial_records` | 0 | `PASS` |
| 6 | Out-of-Range `RSPAN` (`>1.0`) or `N_TLX_Av` (`>100.0`) in Clean Mendeley Table | `silver.nature_mendeley_survey` | 0 | `PASS` |
| 7 | Unflagged Missing `Age` or `VideoGames` in Mendeley Table | `silver.nature_mendeley_survey` | 0 | `PASS` |
| 8 | Derived CRT Reflective Score Calculation Mismatch | `silver.nature_mendeley_survey` | 0 | `PASS` |
