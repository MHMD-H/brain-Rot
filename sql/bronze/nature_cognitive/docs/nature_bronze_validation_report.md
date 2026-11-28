# Nature Cognitive Dataset — Bronze Layer Profiling & Validation Report

> **Historical run record:** This source snapshot is not proven to be the one behind the current views. Its MATCH claims apply to the recorded run only. See [current evidence boundaries](../../../../docs/PROFESSOR_DELIVERABLES.md).

**Database:** `[brain rot]`  
**Schema:** `bronze`  
**Source Name:** `Nature_Cognitive`  
**Status:** COMPLETE — Ready for Silver Layer Cleansing  

## 1. Source-to-Bronze Row Count & Checksum Reconciliation

All 5 source files were registered in `bronze.source_files` with SHA-256 checksums and loaded into separate tables preserving their original grain (`q`, `acc`, `ddm`, unaggregated `rt` trials, and `mendeley_data`) via `bronze.load_nature_bronze`. Executing the load twice produced identical row counts while logging both batch executions in `bronze.ingestion_log`:

| File Name | Version | Target Bronze Table | Expected Rows | Loaded Rows | Result | SHA-256 Checksum |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `q.csv` | `v1.0` | `bronze.nature_q_raw` | 60 | 60 | `MATCH` | `fb4478b359fac113b59768e9336a23611662f7fef3f10052eb14bdaf9f6e9e51` |
| `acc.csv` | `v1.0` | `bronze.nature_acc_raw` | 240 | 240 | `MATCH` | `95f8670442e5b4d565e95a3551acff192cf7c3a0bc99aa50b21eb7a974b60789` |
| `ddm.csv` | `v1.0` | `bronze.nature_ddm_raw` | 240 | 240 | `MATCH` | `3c41552c328242a57acce544ebc8b6f830a8bee08560795eb7d834c7bd090890` |
| `rt.csv` | `v1.0` | `bronze.nature_rt_raw` | 21,480 | 21,480 | `MATCH` | `77d37b3f142cf3587f9e2c498610bccce8f9bf9423320210cbb44c4733e19912` |
| `mendeley_data.csv.csv` | `v1.0` | `bronze.nature_mendeley_raw` | 321 | 321 | `MATCH` | `47bc18022fb4e59c184105dd445bddb12cd2e68232ca0600dbc401f00df1b037` |

## 2. Completeness & Uniqueness Profile

| Column Checked | Total Rows | Blank / Missing Rows | Completeness % | Distinct Populated Values | Duplicate Key Groups |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `nature_mendeley_raw.ID` | 321 | 0 | 100.00% | 321 | 0 |
| `nature_mendeley_raw.Age` | 321 | 1 (`R_4NvnfR`) | 99.69% | 36 | N/A |
| `nature_mendeley_raw.VideoGames` | 321 | 2 (`16832`, `16885`) | 99.38% | 22 | N/A |
| `nature_q_raw.folder_id` | 60 | 0 | 100.00% | 60 | 0 |
| `nature_acc_raw (folder_id, task, measure)` | 240 | 0 | 100.00% | 240 | 0 |
| `nature_ddm_raw (folder_id, task, measure)` | 240 | 0 | 100.00% | 240 | 0 |
| `nature_rt_raw.rt` | 21,480 | 103 | 99.52% | 20,661 | 1 identical trial pair (`folder_id=110, PM, rest, post, BLAU`) |

## 3. Participant Identifier Reconciliation Across Source Files

* `nature_acc_raw` without matching `folder_id` in `nature_q_raw`: **0 orphan rows**
* `nature_ddm_raw` without matching `folder_id` in `nature_q_raw`: **0 orphan rows**
* `nature_rt_raw` without matching `folder_id` in `nature_q_raw`: **0 orphan rows**
* `nature_acc_raw` vs. `nature_ddm_raw` session key `(folder_id, task, measure)` mismatch: **0 rows**

## 4. Raw Observations Recorded for Silver Layer Hand-off (Not Modified in Bronze)

1. **Missing Values:** 1 blank `Age` (`ID = R_4NvnfR`) and 2 blank `VideoGames` (`ID = 16832`, `ID = 16885`) in `nature_mendeley_raw`; 103 blank `rt` values in `nature_rt_raw` (all 103 occur when `success = 'False'`).
2. **Identifier & Header Formats:** `nature_mendeley_raw.ID` mixes 142 numeric IDs and 179 Qualtrics `R_*` IDs; column `[Social media]` contains a space; `acc.csv` and `ddm.csv` order `task` and `interrupt` differently.
3. **Domain & Grain Notes:** `nature_mendeley_raw` has 1 row with `RSPAN = 1.34` (`> 1.0`) and 14 rows with `N_TLX_Av > 100.0`; `nature_rt_raw` preserves all 21,480 individual trials (`600` `train`, `10,440` `pre`, `10,440` `post`) without aggregation.
