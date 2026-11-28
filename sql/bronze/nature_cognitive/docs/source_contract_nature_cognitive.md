# Nature Cognitive Dataset — Bronze Source Contract

> **Snapshot warning (28 November 2026):** This original contract preserves inspected file provenance. Its `podcast`/`no` groups conflict with the recently reported current `rest`/`tiktok`/`twitter`/`youtube` groups. Current file checksum, version, group distribution, and applicability of the stated license to the independent Mendeley file require a source check. See [delivery trace](../../../../docs/AGE_COHORT_INTEGRATION_CATALOG.md#professors-five-view-traceability-report-28-november-2026).

## 1. Source Overview, License, Version & Format
- **Source Name:** `Nature_Cognitive` (Experimental Smartphone Interruption & Cognitive / Media Multitasking Study)
- **Primary Publication / DOI:** Nature Scientific Reports (`https://doi.org/10.1038/s41598-025-92108-x`) & companion Mendeley cognitive/media survey dataset

## Bronze lineage addendum (21 November 2026)

The file-to-table mapping, original columns, row grains, versions, and checksums below form the Bronze catalog. `bronze.source_files.source_file_id` registers each file and `bronze.ingestion_log.batch_id` records each load. The experiment's `folder_id` keys only `q/acc/ddm/rt`; `ID` keys the independent Mendeley survey. No age is documented for the experiment, and no cross-cohort person key exists. Prior load counts are in `nature_bronze_validation_report.md`; they were not rerun here.
- **License:** CC BY 4.0 (Creative Commons Attribution 4.0 International)
- **File Version:** `v1.0`
- **File Format & Encoding:** Comma-separated values (`.csv`), UTF-8 (`CODEPAGE = 65001`); `mendeley_data.csv.csv` uses `CRLF` (`0x0d0a`), while `q.csv`, `acc.csv`, `ddm.csv`, and `rt.csv` use `LF` (`0x0a`).
- **Survey Weights:** None (`N/A` — behavioral laboratory and cognitive psychometric datasets).

## 2. File Inventory, Row Counts, Checksums & Grain Preservation
Per the Nature Cognitive Dataset Bronze rules, the questionnaire, task results, and every available trial are preserved in separate tables at their original grain without aggregating trials into averages:

| File Name | Target Bronze Table | Rows | Columns | Size (Bytes) | SHA-256 Checksum | Row Grain (What One Row Represents) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `q.csv` | `bronze.nature_q_raw` | 60 | 10 | 2,813 | `fb4478b359fac113b59768e9336a23611662f7fef3f10052eb14bdaf9f6e9e51` | One experimental participant (`folder_id`) with questionnaire scores |
| `acc.csv` | `bronze.nature_acc_raw` | 240 | 5 | 7,514 | `95f8670442e5b4d565e95a3551acff192cf7c3a0bc99aa50b21eb7a974b60789` | One participant x task (`LD`/`PM`) x phase (`pre`/`post`) accuracy result |
| `ddm.csv` | `bronze.nature_ddm_raw` | 240 | 8 | 22,044 | `3c41552c328242a57acce544ebc8b6f830a8bee08560795eb7d834c7bd090890` | One participant x task (`LD`/`PM`) x phase (`pre`/`post`) DDM parameter set |
| `rt.csv` | `bronze.nature_rt_raw` | 21,480 | 8 | 1,118,878 | `77d37b3f142cf3587f9e2c498610bccce8f9bf9423320210cbb44c4733e19912` | One individual stimulus trial response (unaggregated trial grain) |
| `mendeley_data.csv.csv` | `bronze.nature_mendeley_raw` | 321 | 12 | 13,565 | `47bc18022fb4e59c184105dd445bddb12cd2e68232ca0600dbc401f00df1b037` | One survey respondent (`ID`) with media use & cognitive test metrics |

## 3. Column Definitions & Codebook by File

### 3.1 `q.csv` -> `bronze.nature_q_raw` (60 rows, 10 columns)
- `folder_id`: Participant identifier (`101` to `415`, 60 unique participants).
- `interrupt`: Experimental interruption group (`twitter`, `rest`, `podcast`, `no`; 15 participants per group).
- `SUQ`: Smartphone Use Questionnaire score.
- `BSMARS`: Bergen Social Media Addiction / Usage scale score.
- `META_CC`, `META_POS`, `META_CSC`, `META_NEG`, `META_NC`: Metacognitions Questionnaire subscale scores.
- `ENGAGE`: Task engagement rating.

### 3.2 `acc.csv` -> `bronze.nature_acc_raw` (240 rows, 5 columns)
- `folder_id`: Participant identifier (`101` to `415`).
- `task`: Cognitive task code (`LD` = Lexical Decision, `PM` = Prospective Memory).
- `interrupt`: Assigned interruption condition (`twitter`, `rest`, `podcast`, `no`).
- `measure`: Measurement phase (`pre` = pre-interruption, `post` = post-interruption).
- `accuracy`: Proportion of correct responses (`0.0` to `1.0`).

### 3.3 `ddm.csv` -> `bronze.nature_ddm_raw` (240 rows, 8 columns)
- `folder_id`: Participant identifier (`101` to `415`).
- `interrupt`: Assigned interruption condition (`twitter`, `rest`, `podcast`, `no`).
- `task`: Cognitive task code (`LD`, `PM`).
- `measure`: Measurement phase (`pre`, `post`).
- `drift`: Drift rate parameter ($v$) from Drift Diffusion Modeling.
- `noise`: Diffusion noise / variability parameter.
- `bound`: Decision boundary separation parameter ($a$).
- `nondectime`: Non-decision time parameter ($t_0$, in seconds).

### 3.4 `rt.csv` -> `bronze.nature_rt_raw` (21,480 rows, 8 columns)
- `folder_id`: Participant identifier (`101` to `415`).
- `task`: Cognitive task (`LD`, `PM`).
- `interrupt`: Assigned interruption condition (`twitter`, `rest`, `podcast`, `no`).
- `measure`: Trial phase (`train` = 600 training trials, `pre` = 10,440 trials, `post` = 10,440 trials).
- `stimulus`: Presented word/non-word stimulus string (UTF-8 German stimuli).
- `success`: Whether a response was recorded before timeout (`True` / `False`).
- `correct`: Whether the recorded response was accurate (`True` / `False`).
- `rt`: Trial reaction time in seconds (blank on 103 non-response timeout trials where `success = False`).

### 3.5 `mendeley_data.csv.csv` -> `bronze.nature_mendeley_raw` (321 rows, 12 columns)
- `ID`: Respondent identifier (142 numeric IDs and 179 Qualtrics `R_*` IDs; 321 unique).
- `Age`: Respondent age in years (1 blank in `ID = R_4NvnfR`).
- `Gender`: Gender code (`1` = 135 rows, `2` = 186 rows).
- `Social media`, `TV`, `VideoGames`: Daily media consumption hours (`VideoGames` has 2 blanks in `ID = 16832`, `16885`).
- `MMI`: Media Multitasking Index score.
- `DASS`: Depression, Anxiety, and Stress Scale score.
- `CRT_Intuitive`: Cognitive Reflection Test intuitive error score (`0` to `3`).
- `RSPAN`: Reading Span working memory score (`1` row `> 1.0` at `ID = 16570`).
- `N_TLX_Av`: NASA Task Load Index average workload score (`14` rows `> 100`).
- `Motivation`: Task motivation score.

## 4. Documented Join Identifiers & Missing-Value Rules
- **Within-Source Experimental Joins:** `folder_id` joins `q.csv` (60 participants) 1-to-many with `acc.csv` (4 rows/participant), `ddm.csv` (4 rows/participant), and `rt.csv` (358 trials/participant) with 0 orphan records. Composite key `(folder_id, task, measure)` joins `acc.csv` and `ddm.csv` 1-to-1.
- **Cross-Cohort Scope:** `mendeley_data.csv.csv` (`ID`, 321 participants) is an independent cognitive cohort and does not share participant keys with `folder_id`.
- **Missing Values:** Represented as empty strings `""` between commas in CSV; loaded as `NULL` via `KEEPNULLS` in Bronze without imputation or row deletion.
