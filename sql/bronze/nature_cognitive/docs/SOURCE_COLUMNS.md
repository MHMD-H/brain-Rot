# Raw cognitive/experiment source columns

Independent cohorts; historical source-field inspection, not a current SQL PASS. Mendeley provenance/license and gender coding remain unverified. Older experiment group labels conflict with the supplied paper; verify the current snapshot.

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
