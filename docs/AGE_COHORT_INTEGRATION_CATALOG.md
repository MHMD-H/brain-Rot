# Age cohorts, concept mapping, and integration catalog

## Shared Drive inventory (21 November 2026)

The [team Drive folder](https://drive.google.com/drive/folders/1pb1aqN-6lljDyb83HqeU40SP1QP9zGX6) was accessible in the browser. Its four top-level folders are `3rd Data`, `Second data`, `The First Data`, and `the first data V0.1`. Relevant files observed in their source subfolders:

| Folder | Files observed |
| --- | --- |
| `the first data V0.1/first data(raw)` | `ZA9166_parents_v1-0-0..dta`, `ZA9166_parents_v1-0-0.csv`, `ZA9166_youths_v1-0-0..dta`, `ZA9166_youths_v1-0-0.csv`, and Google Sheets copies. |
| `The First Data` | FL579 parent and youth volume A, AA, and B Excel files, plus volume C country folders. These are processed outputs, not the questionnaire. |
| `Second data` | `mendeley_data.csv.csv`, a Google Sheets copy, two archives, `Dataset Links.txt`, and `darus_data`. |
| `Second data/darus_data` | `q.csv`, `acc.csv`, `ddm.csv`, `rt.csv`, Google Sheets copies, and `MANIFEST.TXT`. |
| `3rd Data/Orginal` | `o_indresp.csv.zip`; the folder also has `Silver` and `Gold` subfolders. |

This is a folder listing, not a fresh content verification of every file. The source files were not added to Git. The [FL579 processed-workbook folder](https://drive.google.com/drive/folders/1aD4-H9LaxQpZgnmveoWr_Gf74_7m8cDh) contains youth and parent Volume B weighted workbooks. I inspected their question-sheet headings locally; they provide full wording for the selected Q2a, youth Q6a, and SD2 items below. They are aggregate tables, not the original questionnaire/codebook, and do not establish the source-column order of Q8/Q9/Q10 batteries. No questionnaire/codebook file was visible in the inspected Drive folders. Local copies used below matched the source-contract SHA-256 values: Mendeley CSV `47bc18022fb4e59c184105dd445bddb12cd2e68232ca0600dbc401f00df1b037` and the decompressed UKHLS CSV `456bd404d2e2ed0dd597c5ee028883ef800f09fb9c69f824aa6e875e632cc0bc`.

## Scope and run order

This addendum extends the existing source catalogs and lineage. Use three databases on the **same SQL Server instance**: `db_fl579` for youth and parents, `db_uhkl` for UKHLS Wave 15, and `db_nuture` for the independent Mendeley survey and experiment. Run `sql/setup/001_initialize_warehouse.sql` once **in each existing development database** (it uses the selected connection database). Run each source's Bronze table/load/validation, Silver `001`/`002`/`003`, and Gold `001`/`002`/`003` in source order. FL579 Silver `001`/`002`/`003` have no `USE`: select `db_fl579` explicitly in SSMS or run `sqlcmd -d db_fl579`; UKHLS Silver `001` and Gold `001`/`002`/`003` likewise need `-d db_uhkl`. Do not execute table setup or destructive refresh against a shared database. Bronze file paths are explicit runtime arguments: set the two FL579 variables in its loader from SQL Server-readable files, execute `bronze.load_uk_indresp @file_path = N'<server-readable-o_indresp.csv>'`, and `bronze.load_nature_bronze @base_path = N'<server-readable-folder>'`. Credentials and file paths stay local. Then run Silver cohort `004` for each source, FL579 Silver `005_integrate_age_measure.sql`, Gold FL579 `004` and `005`, UKHLS Gold `005`, Nature Gold `004`, and finally FL579 Gold `006` and read-only `007_validate_four_business_marts.sql`. All cross-database references require the three databases on the same instance. A Gold `005` failure must stop the validation sequence; use `sqlcmd -b` for CI. These views retain full Silver and Gold facts.

## Source lineage and cohort rules

| Source and respondent | Original file / column | Bronze → Silver → cohort view → Gold | Row grain / source-local key | Cohort rule and exclusions |
| --- | --- | --- | --- | --- |
| FL579 youth | `ZA9166_youths_v1-0-0..dta` `sd2`; local CSV export carries labels | `bronze.eb_fl579_youths` → `silver.eb_fl579_youths.response_sd2` → `silver.v_eb_youth_16_18` → `gold.fact_eb_youths_survey` / `gold.v_eb_youth_16_18` | Youth response / `uniqid` → `participant_id` | Exact `4/5/6` or `16/17/18 years old` only; other and missing ages stay in full Silver. |
| FL579 parent | `ZA9166_parents_v1-0-0..dta` `sd2`; local CSV export carries labels | `bronze.eb_fl579_parents` → `silver.eb_fl579_parents.response_sd2` → `silver.v_eb_parent_reported_child_16_18` → `gold.fact_eb_parents_survey` / `gold.v_eb_parent_reported_child_16_18` | Parent response about a child / `uniqid` → `participant_id` | Same exact values, interpreted as *reported child* age. `d1` is parent age. No parent–youth link. |
| UKHLS respondent | `o_indresp.csv` `o_age_dv` | `bronze.uk_indresp_raw` → `silver.ukhls_person_wave.age_dv` → `silver.v_ukhls_16_18` → `gold.loneliness_trends_mart` / `gold.v_ukhls_16_18` | Person-wave / `pidp × wave_number` | Clean integer 16–18; negative missing codes become NULL in existing Silver. Only Wave 15 is loaded. |
| Mendeley respondent | `mendeley_data.csv.csv` `Age` | `bronze.nature_mendeley_raw` → `silver.nature_mendeley_survey.age_years` → `silver.v_nature_mendeley_age_18` → `gold.fact_nature_mendeley_cognition` / `gold.v_nature_mendeley_age_18` | Survey response / `ID` → `participant_id` | Exactly 18; existing Silver rejects out-of-domain `RSPAN` / `N_TLX_Av` rows. Full 306-row valid cohort remains. Prior file check: 48 raw age-18, 47 accepted; live count still required. |
| Experiment | `q.csv`, `acc.csv`, `ddm.csv`, `rt.csv` | `bronze.nature_*_raw` → `silver.nature_*` → `gold.fact_nature_task_performance` / `gold.v_nature_experiment_pre_post` | Participant `folder_id`; fact `folder_id × task × phase` | Age undocumented. Excluded from age staging. `acc` and `ddm` join by `folder_id × task × measure`; `rt` is aggregated within those keys. |

Bronze batch references: FL579 `bronze.load_log.batch_id`; UKHLS and Nature `bronze.source_files.source_file_id` and `bronze.ingestion_log.batch_id`. Silver Nature has `silver.transformation_log`; Gold Nature has `gold.build_log`. Prior recorded source counts are 26,297 FL579 youth, 12,737 FL579 parent, 14,868 UKHLS data rows, 321 Mendeley raw / 306 valid, and 60 experimental participants. These are historical file or report counts, not results of the new views.

## Question and measure mapping

`equivalent` below means only the stated age-in-years construct at the stated age subject. It does not mean the respondents or survey instruments are exchangeable. `related_only` means a broad research concept without a shared numeric scale.

| Source / respondent | Original column | Question or definition and verification | Answer / missing / unit / weight | Analytical mapping | Status and reason |
| --- | --- | --- | --- | --- | --- |
| FL579 parent / parent about child | `sd2` | **“SD2. How old is your child?”** Full text verified in embedded label and task example; ZA9166 v1.0.0. | `1`=13, `2`=14, `3`=15, `4`=16, `5`=17, `6`=18 years old; no labeled missing code in `columns.csv`; years; `w1` country or `w87` EU-27 when appropriate. | `age_years`, `age_subject=reported_child` | `equivalent` as age in years, subject kept distinct. Example: `sd2=6` displays **18 years old**. |
| FL579 youth / youth | `sd2` | **“SD2. How old are you?”** verified in youth Volume B `SD2` sheet; source column's embedded `AGE EXACT` label and six-code age scale agree. | Same six age codes and labels; years; `w1` / `w87` by analysis scope. | `age_years`, `age_subject=respondent` | `equivalent` age scale, subject retained. |
| FL579 youth / youth | `q6a` | **“Q6a. What are the main reasons why you use social media? Firstly”** verified in youth Volume B `Q6a` heading and the `q6a` embedded label. | Code labels in `columns.csv`; categorical response, no numeric unit; applicable weights as above. | First stated reason, source specific | `source_specific`; no comparable UKHLS field. |
| FL579 youth / youth | `q2_1_hr`, `q2_1_min` | Q2a school-day **total** screen time. The Volume B heading and `q2_1` label support the construct; complete question wording remains unverified. | `99=DK`; numeric hours 0–24 and minutes 0–60 observed, combined at most 1,440 minutes; output NULL for missing/out-of-domain parts; `w1` / `w87`. | `screen_duration_school_day`, minutes | `source_specific`; total screen time, **not** social-media hours. |
| FL579 youth / youth | `q3_2_hr`, `q3_2_min`, `q3_2_r` | **"Q3b. On a typical day (from Monday to Friday), how much time on average do you think you spend on screens, for each of the following? Using social media"** from youth Volume B Q3b. Both component labels say "Using social media"; `q3_2_r` labels the same activity band. | Numeric hours 0–24 and minutes 0–60 (60 is observed and retained); combined at most 1,440 minutes. `.a=DK`, `.b=Inapplicable` become NULL in numeric Silver components; categorical band `1`=<1h, `2`=1–<3h, `3`=3–<5h, `4`=5h+, `5`=DK, `999`=inapplicable. National `w1`, EU `w87` by analysis scope. | `social_media_minutes_school_day`, minutes | `source_specific`; Q3b source-column linkage supported by component and band labels, distinct from total screen time. |
| FL579 youth / youth | `q7` | **"Q7. Overall, would you say social media have a positive or negative impact on your mental wellbeing (for example your mood, stress levels or how you feel about yourself)?"** from youth Volume B Q7 and matching source stem. | `1`=Very positive, `2`=Rather positive, `3`=Neither, `4`=Rather negative, `5`=Very negative, `6`=Don't know, `.a`=Inapplicable. Ordinal 1–5 only; other values NULL in ordinal; `w1` / `w87`. | `perceived_impact_ordinal`, source-specific perceived impact | `source_specific`; **self-reported perceived impact**, not clinical diagnosis. |
| FL579 parent / parent about child | `q2_1_hr`, `q2_1_min` | Parent Volume B `Q2a` heading asks estimated *child* total screen time on a typical school day; source `q2_1` stem agrees, exact complete wording remains unverified. | `99=DK`; hours 0–24 and minutes 0–60 (including observed 60), combined at most 1,440; missing/invalid parts → NULL; `w1` / `w87`. | `estimated_child_screen_duration_school_day`, minutes | `source_specific`; do not pair with a youth response. |
| FL579 parent / parent about child | `dx1` | **"DX1. To the best of your knowledge, does your child use social media?"** verified in embedded label. | `1`=Yes, regularly; `2`=Yes, occasionally; `3`=No; `4`=Don't know. `w1` / `w87`. | `child_social_media_use_answer_label`, categorical | `source_specific`; use frequency category, not hours. |
| FL579 parent / parent about child | `q6` | **"Q6. Overall, would you say social media have a positive or negative impact on your child's mental wellbeing (for example their mood, stress levels or self-esteem)?"** from parent Volume B Q6. | `1`=Very positive, `2`=Rather positive, `3`=Neither, `4`=Rather negative, `5`=Very negative, `6`=Don't know, `9`=Inapplicable (child not reported as using social media). Ordinal 1–5 only; `w1` / `w87`. | `child_perceived_impact_ordinal`, parent's perception | `source_specific`; not a measured diagnosis or a verified specific concern. |
| FL579 youth / youth | `q8_1`, `q9_1`, `q3_*` | Volume B gives full item wording for Q8a/Q9a/Q3b, but the source `_1`/`_2` order is not verified. | Per-column labels and routed missing values in `columns.csv`; applicable weights as above. | Social-media experience / duration pending linkage | `unverified`; no suffix-based item naming. |
| FL579 parent / parent about child | `q8_*`, `q10_*` | Volume B gives Q8 and Q10 item wording, but source battery-column order is unverified. | Per-column labels and routed `9`/`99` in `columns.csv`; applicable weights as above. | Concerns / actions pending linkage | `unverified`; source columns remain visible with a warning in Gold. |
| UKHLS / respondent | `o_age_dv` | Derived age at interview, Wave 15; wording is a variable definition, not a survey question. | Negative missing codes `-1,-2,-7,-8,-9` → NULL; years; analysis-specific UKHLS weights. | `age_years`, `age_subject=respondent` | `equivalent` age scale, version retained. |
| UKHLS / respondent | `o_sclonely` | Loneliness frequency; item wording **unverified** against questionnaire. | `1`=Hardly ever/never, `2`=Some of the time, `3`=Often; negative codes → NULL; ordinal category; UKHLS self-completion weight where applicable. | `loneliness_score` | `source_specific`; no equivalent FL579 or Mendeley item. |
| UKHLS / respondent | `o_netuse` | Internet-use frequency; exact item wording **unverified**. | Nonnegative code retained, negative → NULL; frequency category, **not hours**; UKHLS weights as applicable. | `net_use_code`, `measure_type=internet_use_frequency` | `related_only` to digital activity. No social-media-hours conversion. |
| Mendeley / respondent | `Age` | Self-reported age field, full wording **unverified**. | Blank → NULL; years; no survey weight documented. | `age_years`, `age_subject=respondent` | `equivalent` age scale. |
| Mendeley / respondent | `Social media` | Daily social-media consumption field, full question **unverified**. | Numeric hours, no weight documented. | `social_media_hours`, `measure_type=social_media_duration` | `related_only` to other digital activity, never equated to UKHLS `o_netuse`. |
| Mendeley / respondent | `MMI`, `DASS`, `CRT_Intuitive`, `RSPAN` | Source-defined media multitasking, distress, reflection, and working-memory measures; instrument wording/version **unverified**. | Source scores; see Nature source contract for domain rules; no weight. | Separate cognitive/well-being facts | `source_specific`; do not pool numeric scores with other studies. |
| Experiment / participant | `accuracy`, `rt` | Task accuracy and trial response time under `folder_id × task × measure`. | Proportion and seconds; blank RT on timeout → NULL; no weight. | Pre/post task performance | `source_specific`; age unknown, independent from Mendeley. |

For all FL579 columns, `sql/bronze/flash_eurobarometer_579/columns.csv` is the complete source-column catalog of code labels, documented missing codes, and weight scope. `silver.eb_fl579_question_metadata` retains source-to-target columns and verification status. Preserve it; reporting must never turn a partial stem into a claimed full question. The new parent view displays the verified full `sd2` question and a readable answer while retaining `sd2_source_response` and `source_person_id`.

## Integration and Gold contract

| Mart / business question | Fact grain and business key | Measures and dimensions / NULL policy |
| --- | --- | --- |
| FL579 youth: how is social-media duration associated with perceived well-being at 16–18? | One youth response; `uniqid` / `participant_id`; `fact_id` and `participant_key` surrogate keys. | Q3b `q3_2_hr/min` school-day social-media minutes; Q7 perceived impact ordinal 1–5 and readable answer; Q6a first reason; youth Q8 battery items remain in Silver until their exact meanings are verified. Age, source, country; `w1` national / `w87` EU. Incomplete/invalid duration → NULL; Q7 DK/inapplicable → NULL ordinal. |
| FL579 parent: how do parents estimate child use, view impact, and report actions? | One independent parent response about a child aged 16–18 (`sd2`); `uniqid` / `participant_id`; `fact_id` and `participant_key` surrogate keys. | Q2a estimated child total-screen minutes; verified `dx1` child social-media use category and Q6 perceived impact; Q8/Q10 raw columns and readable answers with **unverified** item meanings. Age, country; `w1`/`w87`. Specific concerns/actions still blocked on the codebook; no parent-youth pairing. |
| UKHLS: how do loneliness and well-being vary at 16–18? | One `pidp x wave_number` person-wave; existing mart PK and dimension surrogate FKs retained. | Loneliness ordinal/label, isolation, GHQ caseness, SF-12 mental and life satisfaction; age, wave, demographic keys. Individual/self-completion weights by measure; missing codes NULL. `o_netuse` is frequency, social-media hours NULL. Wave 15 only. |
| Mendeley: how do survey media and cognition measures vary, including the age-18 subset? | One validated survey `ID`; existing respondent surrogate key retained. | Source-defined social-media hours, MMI, DASS, cognition and age; no documented survey weight. |
| Experiment: how do accuracy and RT change pre/post by task and interruption? | One `folder_id x task x phase` fact with participant/task-phase surrogate FKs; paired view is one `folder_id x task`. | Accuracy proportion, responded-trial mean RT seconds, trial counts, participant paired deltas, condition/task; summary averages participant deltas. Missing RT NULL; age unknown; no survey weight. |

The existing FL579 dimensions hold geography/person context and facts hold the one-response grain and weights. Gold analytical views join facts to Silver on unique `participant_id`; these views are the business marts. `006_validate_age_integration.sql` checks age/fact reconciliation; `007_validate_four_business_marts.sql` checks mart grain, age, ranges, FKs, source-question lineage, and paired experiment output. UKHLS and Nature `003` validators cover source-specific metrics. Live execution remains pending.

`silver.v_integrated_age_measure` stacks the four compatible *survey-response* cohorts with `UNION ALL` before Gold. Its grain/key is `(source_id, source_response_id, wave_number)`; for NULL wave, uniqueness is within source and response ID. It retains respondent type, `age_subject`, original age column and answer, question/measure definition version, `measure_type=age_years`, and `unit=years`. UKHLS `o_age_dv` is a derived variable rather than a verbatim question, and Mendeley `Age` wording is unverified. The experiment has no documented age and is excluded. `gold.v_cross_study_age_staging` is a compatibility reporting view over Silver; `gold.v_cross_study_age_summary` groups counts by source and subject. It carries no usage or psychological score because the scales are not equivalent. Each `response_count` is an unweighted count, never a pooled effect estimate. There is no person-level cross-study join.

Existing Gold facts remain full population. Gold business views select the youth, parent and UKHLS age subgroups. Youth Gold now pairs Q3b social-media school-day minutes with Q7 perceived impact (not a diagnosis); unverified Q8 items remain outside this youth mart. Parent Gold provides estimated child total-screen minutes, `dx1` social-media use category and Q6 perceived impact; Q8/Q10 specific item meanings remain unverified. Neither hours nor individual people are matched across sources. UKHLS social-media hours stay NULL. Mendeley remains a separate survey analysis with source-specific social-media hours/MMI/DASS/cognition. Experimental paired views compare within participant before group averaging.

## Validation and limitations

## Stage catalog and operational lineage

The table is an index to the existing source contracts, Silver rules, Gold
catalogs and SQL definitions. The named SQL objects, not historical PASS reports,
define the executable transformation. A blank source answer stays `NULL`; no
imputation occurs. Filtered cohort views preserve full Silver tables.

| Source file → Bronze (grain) | Silver → cohort → integration | Gold dimension → fact → reporting mart (grain) | Measure, missingness, weight, validation |
| --- | --- | --- | --- |
| `ZA9166_youths_v1-0-0.csv` -> `bronze.eb_fl579_youths` (`uniqid`, `load_log.batch_id`) | `silver.eb_fl579_youths.response_q3_2_hr/min`, `response_q3_2_r`, `response_q7` -> `silver.v_eb_youth_16_18` | `gold.dim_eb_youths_participants.participant_key` -> `gold.fact_eb_youths_survey.fact_id` -> `gold.v_eb_youth_16_18` (one response) | Q3b social-media minutes 0–1440, Q7 perceived impact 1–5; missing/routed values NULL in derived measures; Q6a reason; Q8 item unverified and excluded from this mart; `w1` national / `w87` EU. Validate FL579 Gold `006` and `007`. |
| `ZA9166_parents_v1-0-0.csv` -> `bronze.eb_fl579_parents` (`uniqid`, `load_log.batch_id`) | `silver.eb_fl579_parents.response_sd2` (child age), `response_q2_1_hr/min`, `response_dx1`, `response_q6` -> `silver.v_eb_parent_reported_child_16_18` | `gold.dim_eb_parents_participants.participant_key` -> `gold.fact_eb_parents_survey.fact_id` -> `gold.v_eb_parent_reported_child_16_18` (one parent response) | `sd2` child 16–18; Q2 child total-screen estimate minutes 0–1440, `dx1` child social-media frequency category, Q6 perceived impact 1–5; Q8/Q10 item meaning unverified; `w1`/`w87`. Validate `006`/`007`; no family join. |
| `o_indresp.csv` → `bronze.uk_indresp_raw`, one raw line (two header lines); `bronze.source_files.source_file_id` and `bronze.ingestion_log.batch_id` | `silver.ukhls_person_wave`, one `pidp × wave_number`, negative missing codes → NULL; `silver.v_ukhls_16_18` → `silver.v_integrated_age_measure` | `gold.dim_*` lookup surrogate keys → `gold.loneliness_trends_mart`, one person-wave → `gold.v_ukhls_16_18` | `o_age_dv` respondent years; `o_sclonely` loneliness ordinal 1=hardly ever/never, 2=some, 3=often; `o_netuse` internet frequency, **not** hours. Social-media hours NULL and documented unavailable. Individual/self-completion longitudinal weights depend on the question; Wave 15 only. Validate UKHLS Silver `003`, Gold `003`, and FL579 `006`. |
| `mendeley_data.csv.csv` → `bronze.nature_mendeley_raw`, one `ID` survey response; `bronze.source_files`/`ingestion_log` | `silver.nature_mendeley_survey` (domain rejects in `silver` logs; no imputation) → `silver.v_nature_mendeley_age_18` → `silver.v_integrated_age_measure` | `gold.dim_nature_mendeley_respondent.respondent_sk` → `gold.fact_nature_mendeley_cognition` → `gold.v_nature_mendeley_age_18`, one valid survey `ID` | `Age=18` subset; social media hours, MMI, DASS, CRT, RSPAN are source-specific; unverified full wording and scale versions. No documented weight. Validate Nature Silver `003`, Gold `003`, FL579 `006`. |
| `q.csv`, `acc.csv`, `ddm.csv`, `rt.csv` → separate `bronze.nature_*_raw` tables; `source_files`/`ingestion_log` | separate `silver.nature_*` objects; join **within experiment** on `folder_id` and task/phase keys; **excluded** from age integration | `gold.dim_nature_participant.participant_sk` + `gold.dim_nature_task_phase.task_phase_sk` → `gold.fact_nature_task_performance` → `gold.v_nature_experiment_pre_post`, one participant × task × phase | `accuracy` proportion, mean RT seconds, task/phase and interruption group; missing trial RT stays NULL and is aggregated according to Nature Gold SQL. Age unknown, no weight. Validate Nature Silver `003` and Gold `003`. |

The FL579 `columns.csv` catalogs original names and *available* value-code labels
for all source fields; `silver.eb_fl579_question_metadata` carries technical
source-to-target mapping and a verification status. These artifacts do not
prove full battery wording. For unverified Q8/Q10 items, display the original
column and source answer label with an explicit `unverified` heading; never
interpret `_1` as a specific concern or action. The source-specific Gold views
are reporting products over physical response facts and geography dimensions.
The [GESIS ZA9166 parent archive note](https://access.gesis.org/dbk/82588)
confirms separate youth and parent samples and v1.0.0; it does not supply a
verified variable-to-battery-item crosswalk. The [European Commission FL579
processed-data listing](https://data.europa.eu/data/datasets/s3686_fl579_eng)
identifies aggregate workbooks, which likewise cannot establish source `_1`
item ordering. Obtain the actual questionnaire and variable codebook before
promoting any unverified item to a named outcome.
The cross-study Gold summary has one row per source × age subject × age ×
measure version, with `response_count=COUNT_BIG(*)` and no survey weight or
pooled behavioral metric.

**Independent validation queries:** `006_validate_age_integration.sql` checks
cohort-to-report counts, full Silver-to-fact counts, integrated key uniqueness,
age/unit validity, Gold FK orphans, source response grain, and parent `sd2`
lineage; source `003` validators check additional domain and fact metrics.
The SQL assertions at the end of `006` raise errors for core defects. A
successful run additionally requires reviewing each displayed result and
source validator output; a historic report is not a run record.

### Local file checks performed

`scripts/validate_local_cohorts.py` read the two existing local FL579 Silver CSV exports, the extracted UKHLS Wave 15 CSV (the validator also accepts ZIP), and the SHA-256-matched Mendeley CSV. It produced aggregate counts only; no individual-level export was written. The script checked source-local key uniqueness, UKHLS row width and age position, Mendeley domain exclusions, `all = cohort + excluded`, distinct cross-source staging keys, and the parent `sd2` source-column → Silver metadata → displayed age-18 lineage. This check passed again on 25 November 2026; Python syntax checks and `git -c core.whitespace=cr-at-eol diff --check` also passed.

| Source | Full rows checked | Selected | Excluded / rejected | Key or row defects |
| --- | ---: | ---: | ---: | ---: |
| FL579 youth Silver export | 26,297 | 10,646 age 16–18 (2,299 / 2,544 / 5,803 by age) | 15,651 outside age range | 0 |
| FL579 parent Silver export | 12,737 | 1,741 reported child age 16–18 (790 / 663 / 288) | 10,996 outside age range | 0 |
| UKHLS Wave 15 source CSV | 14,868 | 510 age 16–18 (152 / 195 / 163) | 14,358 outside age range | 0 duplicate keys or row-width defects |
| Mendeley source CSV | 321 raw / 306 domain-valid | 48 raw age 18 / **47 valid age 18** | 15 domain rejects overall | 0 duplicate IDs |

The age-only `UNION ALL` staging has **12,944 expected source rows** from these checked files. This is a file-based expectation, not a live database result. The parent `sd2` code `6` maps to “18 years old”; the 288 parent age-18 rows satisfy that lineage definition.

### Four-mart local checks (25 November 2026)

Read-only aggregate checks over local FL579 Silver exports: youth cohort 10,646;
`q3_2_hr/min` yielded 10,047 valid school-day social-media durations, including
368 records with exactly 60 minutes, Q7 had 9,795 valid perceived-impact answers,
and 9,509 had both measures for association analysis. Parent cohort 1,741;
Q2a estimates were valid for 1,698 (including 67 with 60 minutes), Q6 impact
for 1,632, and both for 1,590. A 60-minute component is retained; combined
minutes above 1,440 or missing components become NULL. Source files are not
exported. These are file-derived expectations, not live Gold counts.

Experiment source-file check: `q.csv` has 60 participants, `acc.csv` has 240
unique `folder_id x task x phase` rows, with 120 complete participant-task
pre/post pairs. Four observed interruption groups (`rest`, `tiktok`, `youtube`,
`twitter`) each have 15 pre-phase participants per task; `rt.csv` has 20,812
pre/post trials with a nonblank response time. The SQL Gold fact, joins and
participant-paired delta views remain unexecuted on SQL Server.

### Database checks still required

Run `006_validate_age_integration.sql` after refreshing all source marts. Require cohort counts to match their Gold views and the file-based expectations above, zero duplicate integrated keys, duplicate FL579 response keys, invalid cohort ages, invalid screen minutes, or orphan fact keys, and `matched_rows` in the parent `sd2` lineage check to equal 1,741. Run the existing UKHLS and Nature Gold validators for their fact grain and foreign keys. `sqlcmd -S localhost -E -l 3` failed with login timeout on 25 November 2026. No SQL ran against a safe development database, and live Gold grain, foreign keys, and reconciliation remain **unexecuted**. The official FL579 questionnaire/codebook and several instrument versions/wordings remain unresolved; do not infer battery-item labels or start mining until mappings and Gold checks pass.
