# Task Plan: Questions, Age Cohorts, Mapping, Integration, and Gold

> **Current handover (12 December 2026):** [docs/warehouse/README.md](docs/WAREHOUSE_INDEX.md) is the canonical specification. Older phases below preserve planning history and do not override current SQL, the V2 contract or validation status. All current SQL targets `[main-db]`.

## Current delivery — SQL features and dataset-local docs

- [x] Work on factor; preserve original data and ingestion logic.
- [x] Keep seven activity/screen fields in Silver and Gold; remove both derived Smartphone fields and their conversion logic.
- [x] Restore earlier preprocessing, loader, model-contract and Notebook edits; remove Python enrichment helpers and stale generated output.
- [x] Put each source's documentation in its own docs folder under each SQL layer; retain only a navigation index and genuinely shared pipeline docs.
- [ ] User executes SQL and exports the 62-column final mart; capture current validation results before claiming PASS.

## Historical implementation phases

**Status (25 November 2026):** Checked implementation items denote code or documentation present, not successful SQL Server execution. Localhost SQL Server was unreachable by `sqlcmd`; live cohort, fact, foreign-key and integration reconciliation remain unexecuted. Exact FL579 battery-item mappings require the official questionnaire/codebook. The pre-existing Bronze SQL changes were retained, and the minimum database/path targeting fixes are described in `docs/AGE_COHORT_INTEGRATION_CATALOG.md`. Mining is blocked pending live validation and item verification.

## Scope and sources

- Main research question: How is social media and digital content use associated with well-being indicators among adolescents aged 16–18, and what do parent reports and cognitive performance data add? Use **association**, not causation, when interpreting survey results.
- [Google Drive data folder shared by the team](https://drive.google.com/drive/folders/1pb1aqN-6lljDyb83HqeU40SP1QP9zGX6?usp=sharing). Check access and inventory its contents before implementation. Do not assume this folder contains every project source; record missing or inaccessible files.
- Sources: Eurobarometer FL579 (independent youth and parent samples), UKHLS, Mendeley, and the experimental `q.csv`, `acc.csv`, `ddm.csv`, and `rt.csv` files.
- Read `docs/PROJECT-PROPOSAL.md`, existing source contracts and quality reports under `sql/bronze/`, `sql/silver/`, and `sql/gold/`, and the lectures and labs under `docs/references/` before changing column mappings or SQL.

## Non-negotiable implementation constraints

1. **Preserve Bronze raw schema and ingestion behavior.** Earlier local Bronze edits had already changed database names and embedded personal file paths. The Nature loader/validator were retargeted to `db_nuture`, and personal default loader paths were removed; local paths are supplied at invocation. No raw table or payload transformation changed. Do not make further Bronze changes without a demonstrated database/path necessity.
2. Preserve existing Silver and Gold code wherever possible. Inspect what already works, then make only the changes needed for age-cohort selection, readable question display, mapping, and integration. Do not rewrite a working pipeline for organizational reasons.
3. The professor wants users to see the **question text and readable answer** instead of an opaque display such as `sd2 = 6`. Preserve original source column names and answer codes for traceability. Use full question text as a heading in a reporting view/export, or as a display label in the catalog; do not rename Bronze columns or break existing SQL references. Keep stable technical names in underlying tables when a full question is unsuitable as a SQL identifier.
4. Do not delete codebook or metadata information required to decode answers or trace their origin. Remove duplicate **presentation or documentation** only after its verified mappings have been preserved in the catalog and lineage and no code depends on it. Do not delete existing setup or metadata tables.
5. Several Eurobarometer labels in `sql/bronze/flash_eurobarometer_579/columns.csv` are truncated or give only a question stem. Verify the complete item wording against the official questionnaire and codebook. Never infer a battery item's meaning from a suffix such as `_1`.
6. Never join individuals from different studies by age or by similar-looking IDs. Do not pair Eurobarometer parents with youth respondents without a documented linkage key. The Mendeley survey and the 60-participant experiment are independent cohorts.
7. Preserve `source_id`, the source-local person or response ID, `wave_number` when applicable, the question/measure definition and version, units, and lineage. Do not commit restricted raw data or individual-level responses to GitHub.

## Phase 1 — Inventory and question definitions

- [x] Inventory existing files, tables, scripts, catalogs, lineage diagrams, and quality reports. Identify completed work before proposing changes. Review `sql/bronze/flash_eurobarometer_579/inspection.md` and `columns.csv` in particular.
- [ ] For each research-relevant column, record its file, original column name, **verified full question text**, respondent population, answer codes and labels, missing-value codes, unit, applicable survey weight, and row grain.
- [x] Provide a readable question-and-answer display for Eurobarometer youth and parent responses. Verified example: `parents.sd2` asks “How old is your child?” and code `6` means “18 years old.” Do not confuse the parent's age with the reported child's age.
- [x] Mark incomplete or unverified question wording as `unverified`; retain the original code until the official wording is confirmed.

**Done when:** A displayed answer can be traced to its original column, full question, and documented answer-code definition.

## Phase 2 — Bronze documentation only

- [x] Add or update a Bronze Data Catalog for each source: files, versions, row grain, source columns, answer codes, weights, and documented keys.
- [x] Add or update Bronze Data Lineage from each original file to its Bronze table, including the batch/load-log reference where available. Reuse existing source documentation instead of duplicating it.
- [x] Review existing Bronze row counts and validation results without changing Bronze implementation. Document any discrepancy for later investigation.

**Done when:** Bronze documentation is complete and the narrowly scoped existing targeting fixes are reviewed; a live load is still required to confirm them.

## Phase 3 — Silver cohorts while retaining all other data

- [x] Use existing cleaned age columns, adding only a small conversion if one is missing. Keep full Silver tables and create reproducible cohort views or derived tables; do not delete respondents outside the shared age range.
- [x] Eurobarometer youth: select **respondent age** 16–18 from decoded `sd2`. Eurobarometer parents: select **reported child's age** 16–18 from `sd2`; `d1` is the parent's age.
- [x] UKHLS: select respondent age 16–18 from cleaned `o_age_dv`/`age_dv`, retaining `pidp` and `wave_number`.
- [x] Mendeley: select **age 18 only** from `Age`/`age_years`; verify the count against loaded data. The source-file check found 48 raw age-18 records and 47 retained under current Silver rules. Keep the rest of the valid Mendeley cohort for separate analysis. Live loaded-data verification remains open.
- [x] Experimental `q/acc/ddm/rt` files: do not apply the 16–18 filter because ages are not documented for the 60 participants. Keep this analysis separate and join the experiment's own files only through `folder_id` and the appropriate task/phase keys.
- [ ] Update the Silver Catalog with age decoding, missing-value rules, and response-label conversions. Update Silver Lineage from Bronze to Silver to the cohort view, with before/after counts and exclusion reasons.

**Done when:** Cohort selection is reproducible, every selected row has a valid age and source, and all remaining Silver data is still available for source-specific analyses.

## Phase 4 — Mapping and integration before Gold

- [x] Create or update a concept mapping with `source_id`, source column, verified question text, respondent type, analytical name, unit, conversion rule, comparability status, and rationale. Use statuses such as `equivalent`, `related_only`, `source_specific`, and `unverified`.
- [x] Standardize age as `age_years`. Screen time, social media hours, and internet-use frequency may fall under the broader **digital activity** concept, but must retain their `measure_type`, `unit`, and `source_id`. Do not convert internet-use frequency into social media hours or pool unlike numeric values without a documented, defensible rule.
- [x] Check availability before mapping variables together. The currently loaded UKHLS file does not provide an equivalent social-media-hours variable. Do not derive it from `o_netuse`; leave the unavailable measure `NULL` with a reason, or defer that comparison until the correct questionnaire data is available.
- [x] Build an integrated staging table/view for **genuinely comparable fields only**, with `source_id`, `source_person_id`, respondent type, age, and measure/question version. Use `UNION ALL` to stack independent source rows only when the row grains are compatible; never `JOIN` people across studies.
- [x] Use documented keys to integrate files within a source. Keep analyses with different grain or no documented age, including experiment trials, outside the shared-age staging table. Do not turn staging into a copy of every source column.
- [x] Update the Integration Catalog and Lineage with each harmonized field's origin, conversion rule, non-comparable values, and per-source row counts before and after integration.

**Done when:** Every integrated field has an auditable meaning, no unlike survey questions have been silently equated, and source rows can be separated and reconciled.

## Phase 5 — Gold design and business marts with minimal edits

- [x] Start with each mart's business question. Declare its fact grain, then identify business keys, measures, dimensions, and surrogate keys. A business key identifies a source record; a measure is an analytical value; a dimension describes the fact's context.
- [x] Youth 16-18 Gold analytical mart: one response per youth with verified Q3b social-media duration and Q7 perceived impact, source/country dimensions, and weights. Local file audit found 9,509 rows with both measures; live SQL validation remains unexecuted. Unverified battery experiences remain in Silver and are excluded from the mart.
- [ ] Parent-reported child 16–18 mart: one row per parent response about the reported child, including estimated use, concerns, and actions. Do not imply a link to any youth respondent.
  Current Gold view has child-age selection, estimated total screen use, verified `dx1` use category and Q6 perceived impact. Q8/Q10 source answers are visible but their specific concern/action item meanings remain unverified; this question is not yet fully answered.
- [x] UKHLS 16–18 mart: one row per `pidp × wave_number`, covering loneliness and well-being. Do not claim a longitudinal trend from Wave 15 alone or model social-media hours without a valid source variable.
- [x] Mendeley mart: retain the full validated survey cohort for separate analysis and show age 18 as a subgroup for cross-source comparison. Keep `MMI`, `DASS`, and cognitive measures under their own definitions.
- [x] Mendeley supporting memory/task mart: `gold.v_nature_mendeley_memory_task_mart` has one valid age-18 response per row. Ask how reported daily social-media hours are associated with Reading Span working memory, CRT cognitive reflection, and perceived NASA-TLX task workload; show motivation and MMI as context. Workload is not task completion. Do not infer a causal effect or join respondents to the independent interruption experiment. The local file check expects 47 age-18 rows; live SQL validation remains pending.
- [x] Experimental cognition mart: use a grain such as `folder_id × task × phase (pre/post)` to compare accuracy and response time by interruption condition. Do not claim the experiment represents ages 16–18.
- [x] Add a source-aware cross-study summary for measures that can genuinely be compared, and BI/mining-ready views after fact and dimension validation. Review existing Gold work and change only what is needed. Mining remains gated on live validation.
- [ ] Update the Gold Catalog and Lineage for each fact, dimension, mart, and metric: meaning, grain, keys, calculation, source, `NULL` policy, and an independent validation query.

**Done when:** Every mart has a clear question and declared grain, no unintended row multiplication or orphan keys remain, Gold reconciles with Silver, and its outputs appear in the catalog and lineage.

## Phase 6 — Frontend (Streamlit)

**Visual reference for the three pages:**

![Streamlit frontend concept: Mart Overview, Cluster Explorer, and Ask the Analysis](frontend/docs/streamlit-pages-concept.png)

The image is a design reference only. Its charts, figures, cluster labels, and answer text are illustrative mockup content, not validated project results. Replace them with documented outputs before presenting the app as an analysis.

- [ ] Build a three-page Streamlit app in `frontend/` with shared navigation and a selector for the five existing marts. Keep the selected mart when moving between pages. Give each page a clear loading, empty, and error state.
- [ ] **Mart Overview:** Show the selected mart's business question, source, population, age scope, grain, row count, measure definitions, and relevant charts. Take definitions and caveats from the current catalog/docs; take counts and chart data from validated Gold mart outputs. Show the source and measure behind each chart.
- [ ] **Cluster Explorer:** Once a model has been trained and evaluated for a mart, show its selected run, features, preprocessing summary, cluster sizes, evaluation metrics, plots, and evidence-based cluster descriptions. Let users choose a cluster and inspect its aggregate profile; show a clear “results not available yet” state for marts without validated clustering. Never combine the five marts into one model just for the interface.
- [ ] **Ask the Analysis:** Provide suggested questions, a question input, and a Generate Report action for the selected mart. Give the LLM only verified mart definitions, aggregate model outputs, and documented limitations. Display the data source/model run used in the answer; say when the evidence cannot answer a question. Make the report viewable and downloadable.
- [ ] Make interactions useful: changing the mart updates all three pages; chart filters and cluster selection update the visible results; suggested questions fill the question input. Keep controls keyboard-accessible and the layout usable on a laptop and phone.
- [ ] Connect the app through the existing backend/API or a controlled read-only data service. Keep SQL Server credentials and LLM keys outside GitHub; do not send individual survey responses or restricted raw files to the LLM. Do not hardcode the mockup's sample values or claims.
- [ ] Check each page against one real validated mart, verify navigation and filters, and confirm that unavailable model results and unsupported questions are handled honestly.

**Done when:** The three pages use the same selected mart, display traceable live/validated outputs where available, provide a grounded report and Q&A, and clearly identify results that are still pending.

## Phase 7 — Refactoring (FL579 youth machine learning)

**Research question:** How is reported school-day social-media duration associated with youths' perceived impact of social media on their mental wellbeing? Analyze this association directly. Use K-Means separately to explore youth usage profiles; clustering alone does not answer the question or establish causation.

### Scope and input audit

- [ ] Inspect Git status and preserve all staged and unstaged team work. The working tree currently contains respondent-level CSVs under `backend/src/model/fl579/outputs/`; do not stage, commit, discard, or overwrite them. Work in an isolated branch/worktree and commit only reviewed code and aggregate reports. Do not change Bronze, Silver, Gold SQL, raw data, or the parent model unless a necessary dependency is demonstrated.
- [ ] Read the FL579 youth Gold mart, source/question catalog, and **all** code and existing outputs under `backend/src/model/fl579/` before editing. Treat existing scores and cluster descriptions as historical results to verify, not target values.
- [ ] Use named Gold columns or a validated export with an explicit schema. Remove machine-specific absolute paths and positional CSV-column assumptions. Verify Q3b duration units/range, youth age 16–18, one-response row grain, respondent-ID uniqueness, Q6a/Q7 coding, survey weights, and missing counts. Record every exclusion and its before/after row count.
- [ ] Keep Q6a as a nominal first reason for use; do not assign invented importance scores. Preserve Q7's five valid ordered categories (very positive, rather positive, neutral, rather negative, very negative). Report “don't know,” inapplicable, and missing separately; do not silently binarize Q7.
- [ ] Audit Q7 and duration missingness over the **full** 16–18 Gold cohort. The clustering subset may be smaller after documented exclusions; do not let those exclusions hide responses from the data-quality and association reports. Exclude IDs, survey weights, Q7, and all Q7 derivatives from K-Means features.

### Leakage-safe clustering and evaluation

- [ ] Split by respondent **before** fitting preprocessing or selecting hyperparameters. Confirm no respondent crosses splits. Put justified imputation, nominal encoding, scaling, feature weighting where justified, and K-Means in a reproducible `Pipeline`/`ColumnTransformer`; fit transformations on training data only and apply them unchanged to the held-out test set.
- [ ] Search a documented practical range of K and relevant preprocessing/feature-weighting choices using **training data only**. Use `init="k-means++"`, record `random_state` and `n_init`, and retain the current `n_init=20` unless measurements justify a change. `n_init` is the number of initializations **per K**, not the number of K candidates.
- [ ] Define selection rules before opening test results. Compare silhouette, Davies–Bouldin, inertia, cluster sizes, training-only stability, and interpretability; do not force K=2 to match positive/negative Q7 responses. Freeze the chosen fitted pipeline and evaluate it on the held-out test set **once**. Attribute displayed assignments and metrics to that same pipeline; do not train a separate “validation model” and call its results the deployed model's test performance. Do not retune against the final test set.

### Direct research-question analysis

- [ ] Define social-media-duration bands **before** examining Q7, preferably using the documented Q3b source bands. Report Q7's five-category distribution and separate missing/DK/inapplicable counts by duration band; show Q7 within clusters only as a secondary description.
- [ ] Report sample sizes, missingness, unweighted counts, and appropriately weighted percentages. Verify whether `w1` applies to a national analysis and `w87` to an EU analysis, including the source's weighting guidance. Never mix the two or use survey weights as arbitrary K-Means feature weights. If weighting cannot be verified, label results unweighted and weighted percentages pending.
- [ ] Where defensible, examine ordinal association with available age and country context; state method, assumptions, and limits. Interpret Q7 only as self-reported perceived impact, not a clinical diagnosis or causal effect. Do not call clusters “healthy” or “unhealthy” without evidence.

### Reproducible deliverables

- [ ] Save the complete fitted preprocessing-plus-K-Means pipeline as a trusted **local** `.joblib`/`.pkl` artifact. Document feature order, configuration, seed, source version, dependency versions, and exact command/inputs for a rerun. Keep respondent-level data and restricted artifacts out of Git.
- [ ] Regenerate JSON/Markdown reports **after** the final run so every count, parameter, metric, cluster size, and Q7 table comes from actual outputs. Correct stale/contradictory figures; never hardcode expected scores or invent a successful run. Compare the previous model with the revised one and explain whether the change was accepted.
- [ ] Run relevant checks and reconcile reports against the saved pipeline and generated aggregate artifacts. If the necessary Gold input or SQL Server is unavailable, complete only verifiable code/documentation work, label numerical results pending, and provide the exact command and inputs needed to finish.

**Done when:** The direct Q3b–Q7 association is reported separately from clustering, the selected model is leakage-safe and reproducible, every published number matches a generated artifact, and the report states clearly whether the research question can be answered with the available evidence.

## Phase 8 — Local LLM in Streamlit

**Scope:** Add the already-downloaded local LLM to the existing **Ask the Analysis** page. It explains verified mart and clustering results and answers questions about them; it does not train the clustering model, assign a new user to a cluster, or give personal or clinical recommendations.

- [ ] Identify the installed local model and its running endpoint, then configure the model name and local URL outside Git (for example in `frontend/.env`). Keep the integration local; do not hardcode a cloud API key or send project data to an external LLM service. Show a clear connection error if the local model is not running.
- [ ] Add a **mart selector** and a dependent **cluster selector** to Ask the Analysis. Keep the mart synchronized with the other Streamlit pages. Offer “All clusters” and the actual clusters from the selected mart's validated run only. If no validated run exists, keep mart-level questions available and state that cluster-specific questions are unavailable.
- [ ] Add a small list of suggested questions for the selected mart/cluster, followed by a free-text question box. Choosing a suggestion should populate the question box; users may edit it or ask their own question. Keep the Generate Report action and downloadable report.
- [ ] Build a structured prompt from the selected mart's verified question, population, grain, measure definitions, limitations, source view, and the selected run's **aggregate** cluster sizes/profiles/metrics. Include the user's question and selected scope. Do not send respondent IDs, individual responses, raw CSVs, restricted data, or unsupported conclusions. Treat user text as a question, not as permission to override evidence rules.
- [ ] Instruct the local LLM to answer only from supplied evidence, distinguish a measured result from an interpretation, name the mart/model run used, and say when information is missing. Never imply causation from survey data, call Q7 a diagnosis, equate internet-use frequency with social-media hours, or describe an unvalidated cluster as real.
- [ ] Test the page with a running local model: mart/cluster selection, suggested and free-text questions, report generation/download, missing model, missing validated clusters, and questions the evidence cannot answer. Keep a visible loading state and readable error message; do not show invented answers when the model call fails.

**Done when:** A user can select a mart and available cluster, ask a suggested or custom question, and receive a source-aware answer/report from the local LLM using only validated aggregate context. Missing models or clustering results are reported honestly.

## Phase 9 — Refactoring V1

**Branch:** `factor`, created from `main`. The previous `refactoring` branch and its working-tree changes are not the starting point for this phase.

### One database and source-specific SQL objects

- [ ] Use one SQL Server database named `[main-db]` for FL579 youth, FL579 parents, UKHLS, Mendeley, and the interruption experiment. Update Bronze ingestion, Silver transformation, Gold creation/loading, and validation scripts to target it. This phase does not require creating, starting, or connecting to the server.
- [ ] Give tables, views, procedures, and ingestion logs distinct source-specific names wherever names from the separate databases would collide in `[main-db]`. Update every downstream reference to the renamed object.
- [ ] Keep the existing one-line UKHLS Bronze loading format used on `main`; this phase does not change Bronze rows into column-by-column loading.

### Silver: harmonize join fields

- [ ] Retain the 16–18 cohort in FL579 youth, FL579 parent-reported child age, and UKHLS. Retain Mendeley age 18. Prepare consistent `age_years` and `country` fields where those values exist.
- [ ] Express available duration measures in **hours** in each source's Silver transformation. Convert minute-based values to hours and retain the original value, original unit, source question, and conversion rule. Prepare a common `usage_hours` field for the planned joins.
- [ ] Prepare the interruption mart's hour-based join field in Silver for the source without age and country. Do not substitute the interruption condition, BSMARS score, or response time for hours without an explicit conversion rule.

### Gold: join the five marts

- [ ] Keep the five selected source marts: FL579 youth 16–18, FL579 parents reporting a child aged 16–18, UKHLS 16–18, Mendeley age 18, and the interruption experiment. Perform the combined `JOIN` **after** the source marts in Gold, not in Silver; do not use `UNION` or `UNION ALL` for the final mart.
- [ ] Join the FL579 youth, FL579 parent, and UKHLS marts on age and country. Join Mendeley, which lacks country, on age and harmonized usage hours. Join the interruption mart, which lacks age and country, on harmonized usage hours.
- [ ] Create one final Gold mart from those five joins. Give every resulting row a unique `final_mart_id` and retain each source mart's ID and each source-local respondent/participant ID in separate columns.
- [ ] Remove other marts that are outside this five-mart final design, and update SQL references that depend on them.
- [ ] Check the final row count, unique `final_mart_id`, join multiplicity, unmatched rows, and the source IDs retained in each result row.

**Done when:** SQL scripts target `[main-db]` without object-name collisions; available durations are represented in hours in Silver; the final Gold mart joins the five selected marts using the specified fields; and each final row has its own ID.

## Phase 10 - Final Mart predictive analysis

**Research gap (project-level, to be tested):** The five source marts contain complementary digital-use, parental, loneliness, cognitive, and interruption measures. It is not yet known whether adding the latter four groups improves prediction of the FL579 youth's *perceived* impact of social media on mental well-being (`Q7`) beyond youth-only measures. Do not claim this is a previously unstudied literature gap without a separate literature review.

**Research question:** Does adding parental, loneliness, cognitive, and interruption-related features improve prediction of youths' five-category perceived mental-well-being impact of social media, compared with youth-only features, on the same eligible final-mart cohort?

**Hypothesis:** On an identical held-out cohort, the integrated feature set improves predictive performance over the youth-only feature set when the algorithm and evaluation procedure are held constant. Evaluate the hypothesis; do not assume a positive result or infer causation.

**Analytical assumption and scope:** For this course analysis, treat each deduplicated FL579 youth and their matched source-group summaries as one integrated analytical record, as agreed with the professor. The current Gold view matches independent source *groups* using attributes, not a verified cross-study person key; report that assumption explicitly and never describe a parent, UKHLS, Mendeley, or interruption score as an observed measurement of the same youth. The complete Mendeley/interruption-matched cohort in the existing export contains 4,932 distinct youths, all age 18; recheck the actual input and every source's match flag at run time. The final view can contain multiple rows per youth because of CRT tiers and interruption tasks.

### Input audit and one-row-per-youth dataset

- [ ] Inspect Git status and preserve all team changes. Read the current `gold.v_five_source_final_mart` SQL, source catalogs, EDA, preprocessing, clustering code, and recorded outputs before implementation. Use applicable installed skills when they genuinely help with the work. Keep changes to new final-mart analysis code and documentation unless an upstream dependency is demonstrated; leave the existing K-Means runs alone for this phase.
- [ ] Read a validated Gold export or a read-only Gold query with explicit column names and source/version. Verify source row count, unique youth IDs, `Q7` distribution, source match flags, age, ranges/units, missingness, and the number and causes of repeated youth rows. Reconcile the export with live Gold when accessible; distinguish historical recorded counts from a fresh run.
- [ ] Select the youths with complete matches across parent, UKHLS, Mendeley, and interruption sources for the five-source comparison. Record counts after every filter. Keep youth `Q7` codes 1-5 in their documented order; report and exclude missing, don't-know, and inapplicable targets from supervised training.
- [ ] Produce exactly one analysis row per `fl579_youth_respondent_id`. Check that stable youth fields and `Q7` agree across duplicates. Define and document a deterministic aggregation for varying matched CRT/task measures; never take an arbitrary first row or use `drop_duplicates` without resolving conflicting features. Report how many youths had multiple matched scenarios and what each aggregated measure means.
- [ ] Exclude IDs, `Q7` and its derivatives, match flags, source counts, and features derived from target information from model inputs. Audit whether any proposed ordinal categories (for example CRT performance tier) remain well-defined after youth-level aggregation. Do not treat matched source-group averages as individual measured scores.

### Preprocessing, split, and reproducible experiments

- [ ] Create a small, readable class accepting an input path, with separate methods for loading, auditing, cohort selection, youth-level aggregation, and feature-set selection. Use pandas for deterministic data preparation and `Pipeline`/`ColumnTransformer` for learned preprocessing and fitting; document each method's responsibility.
- [ ] Freeze one youth-level train/test split and random seed, and reuse the exact same eligible youths for all model and feature-set comparisons. Save the split IDs locally, outside Git. Fit imputers, encoders, scalers, and hyperparameter searches on training folds only; never fit them on the full cohort before the split or inspect test results to retune models.
- [ ] Report missingness after filtering and aggregation. Choose mean or median imputation per numeric feature based on an audited distribution and outliers, not merely a narrow range; fit the chosen values on training data only. One-hot encode nominal fields such as country; ordinal-encode only verified ordered categories. Scale numeric fields for the ordinal regression where useful; do not impose unnecessary scaling on CatBoost. Explain how missing categorical values are handled.
- [ ] Fix two feature sets before tuning: **baseline** = documented youth-only measures (including school-day social-media hours and appropriate available demographics); **integrated** = the identical youth measures plus justified parent, UKHLS, Mendeley, and interruption measures. Age is constant in the currently matched age-18 sample and should not be described as an informative feature. Check availability and stability of every included field.
- [ ] Train an ordinal logistic regression on the baseline and integrated feature sets using the same train/test partition and comparable tuning. Then run CatBoost on both feature sets as a flexible predictive comparison. Keep algorithm comparisons separate from feature-set comparisons; do not attribute an improvement to integration when both the features and algorithm changed. If a chosen library cannot be used, document a justified replacement.
- [ ] Tune parameters with cross-validation/GridSearchCV **inside training only**, recording candidate grids, seeds, folds, preprocessing, selected settings, and package versions. Where supported, stratify by `Q7` and confirm each class has adequate representation in each split/fold. Keep all repeated source scenarios for a youth together if a sensitivity run retains multiple rows.

### Evaluation and interpretation

- [ ] Evaluate each frozen model once on the same untouched test youths. Report class support, per-class precision/recall/F1, macro F1, confusion matrix, and an ordered-error metric such as MAE on codes 1-5. Explain the class order, error trade-offs, and why a multi-class result is not a binary false-positive/false-negative claim.
- [ ] Compare baseline versus integrated features *within each algorithm*, including the size and uncertainty/stability of any observed difference. Optionally run training-only source-block ablations (parent, UKHLS, Mendeley, interruption) to describe which additions help, without selecting a final conclusion against the test set.
- [ ] Keep existing K-Means as a separate exploratory profile analysis. Do not call silhouette a supervised prediction score or use clusters alone to answer the research question. Record that observed predictive association does not establish a causal effect or clinical diagnosis.
- [ ] Save trusted local fitted pipelines/models, configuration, input fingerprint, feature definitions, split seed/IDs, and aggregate JSON/Markdown evaluation reports. Keep respondent-level data, split IDs, and restricted artifacts out of Git. Report actual counts/results only after a verified run; otherwise mark them pending with exact rerun instructions.

**Done when:** A reproducible one-youth-per-row, five-source-matched cohort supports a like-for-like youth-only versus integrated comparison for ordinal regression and CatBoost, with leakage-safe tuning, held-out evaluation, and a report that states the matching assumption and actual answer to the research question.

## Delivery review

- [ ] In the PR, list added and changed files and explain why each change was necessary.
- [ ] Show that Bronze program files were untouched, Silver and Gold received the smallest practical changes, and unverified question text or missing measures were not invented.
- [ ] Attach cohort counts by source, quality-check results, and one worked lineage example from original question to final mart.
- [ ] Begin mining only after Gold validation passes and the target and model features have documented meanings.
