# Final mart V1 — unified EDA and ML report

## Source and question

**Question:** Do youth responses about perceived social-media impact (FL579 Q7) differ in predictive performance when Priority 2 youth and matched source-group summaries are added to the baseline? This is prediction and association, not causation or clinical diagnosis.

- Local export: `final-mart-V1.csv`; SHA-256: `879b6f5ce276e3c4d017d7dc4020b83cccd01b7e297a88b9856ca457f91ca1b8`. The supervised and clustering runs used the same file. Live SQL Server reconciliation has **not** been performed.
- Headerless V1 export: **55 columns**, 23,553 scenario rows and 10,047 distinct FL579 youths (ages 16–18). The grain is one integrated youth × matching scenario row, not one person per row.
- Repeated youths in the source: 4,032; maximum rows per youth: 6. Independent datasets have no verified shared person identifier: matched summaries must not be described as observations on the same youth.

### Source audit

| Check | Value |
|---|---:|
| Missing `youth_perceived_impact_ordinal` | 800 rows |
| Missing `youth_perceived_social_time_code` | 621 rows |
| Missing `youth_primary_social_reason_code` | 675 rows |
| Missing `parent_avg_total_screen_hours` | 1,704 rows |
| Missing `ukhls_avg_loneliness_score` | 192 rows |
| Missing `mendeley_avg_crt_score` | 6,015 rows |
| Missing `interruption_avg_post_rt_seconds` | 6,015 rows |

The original Q7 code direction is 1 very positive, 2 rather positive, 3 neutral, 4 rather negative, 5 very negative. Q7 is a perceived impact question.

## Cohort, labels and split

| Step | Scenario rows | Distinct youths |
|---|---:|---:|
| source | 23,553 | 10,047 |
| parent_matched | 21,849 | 9,083 |
| ukhls_matched | 21,849 | 9,083 |
| mendeley_matched | 16,490 | 3,724 |
| interruption_matched | 16,490 | 3,724 |
| Exclude neutral Q7 (code 3) | −5,752 | — |
| Exclude other/missing Q7 | −212 | — |
| Eligible binary sample | 10,526 | 2,367 |

Binary label `positive` combines original Q7 1/2; `negative` combines 4/5. Neutral and missing/other responses are excluded, not relabeled. This choice changes the population being modeled.

The fixed-seed (42) 80/20 stratified split holds out 474 youths (2,090 scenario rows) and trains on 1,893 youths (8,436 rows). All rows of each youth stay together in the outer split and all three CV folds. CV selects hyperparameters by **youth-level accuracy**. Per-youth probabilities are averaged over that youth's repeated rows before prediction. The held-out test gives each youth one vote. Row metrics in the audit are diagnostics only.

## Features and preprocessing

- Baseline: `youth_social_media_hours`, `country`, `gender_group`.
- Priority 2 integrated: baseline plus FL579 youth perceived social time, primary reason, Q6b and Q10 selection flags; parent total screen time; UKHLS loneliness and GHQ means; Mendeley CRT and RSpan; interruption post-response time and accuracy delta.
- Excluded: respondent/scenario IDs, Q7 target and derivatives, match/count fields, parent perceived-impact target-like mean, hour-band duplicate, and category fields not in the agreed feature sets. Age is constant in the fully matched cohort.
- Numeric columns: training-fold median imputation; nominal country/gender and youth answer codes: one-hot encoding with unknown handling. Ordinal Logistic also scales numeric data and uses a degree-3 spline (four knots) for social-media hours. Preprocessors are fit only on training folds and saved with their models. No whole-export fit supplies supervised preprocessing statistics.
- The Ordinal Logistic model has two ordered classes after grouping; it is fitted on CPU. XGBoost and CatBoost use GPU for fitting in this run. The model grid and chosen hyperparameters are retained in the local audit.

## Held-out evaluation — one vote per youth

| Model | Features | CV accuracy | Test accuracy | Macro F1 | Positive recall | Negative recall |
|---|---|---:|---:|---:|---:|---:|
| `ordinal_logistic` | Baseline | 62.81% | 60.76% | 58.07% | 76.69% | 40.38% |
| `ordinal_logistic` | Priority 2 integrated | 70.95% | 69.83% | 68.73% | 78.95% | 58.17% |
| `xgboost` | Baseline | 61.75% | 61.81% | 59.15% | 77.82% | 41.35% |
| `xgboost` | Priority 2 integrated | 71.63% | 71.10% | 69.61% | 83.08% | 55.77% |
| `catboost` | Baseline | 60.96% | 59.92% | 57.89% | 72.93% | 43.27% |
| `catboost` | Priority 2 integrated | 70.73% | 71.94% | 70.71% | 82.33% | 58.65% |

**Confusion matrices:** rows are actual positive/negative; columns are predicted positive/negative. Each cell counts distinct youths.

| Model and features | Actual positive → positive | Actual positive → negative | Actual negative → positive | Actual negative → negative |
|---|---:|---:|---:|---:|
| `ordinal_logistic_baseline` | 204 | 62 | 124 | 84 |
| `ordinal_logistic_priority2_integrated` | 210 | 56 | 87 | 121 |
| `xgboost_baseline` | 207 | 59 | 122 | 86 |
| `xgboost_priority2_integrated` | 221 | 45 | 92 | 116 |
| `catboost_baseline` | 194 | 72 | 118 | 90 |
| `catboost_priority2_integrated` | 219 | 47 | 86 | 122 |

Test class support (same held-out youths for every model): positive **266**, negative **208**.

### Chosen training settings

| Experiment | Selected parameters |
|---|---|
| `ordinal_logistic_baseline` | `C=0.1` |
| `ordinal_logistic_priority2_integrated` | `C=0.1` |
| `xgboost_baseline` | `n_estimators=300`, `max_depth=2`, `learning_rate=0.04`, `subsample=0.9`, `colsample_bytree=0.9`, `min_child_weight=3` |
| `xgboost_priority2_integrated` | `n_estimators=300`, `max_depth=2`, `learning_rate=0.04`, `subsample=0.9`, `colsample_bytree=0.9`, `min_child_weight=3` |
| `catboost_baseline` | `iterations=400`, `depth=4`, `learning_rate=0.04`, `l2_leaf_reg=3` |
| `catboost_priority2_integrated` | `iterations=400`, `depth=4`, `learning_rate=0.04`, `l2_leaf_reg=3` |

The highest held-out accuracy in this six-run comparison is CatBoost with Priority 2 integrated features. This does not validate the independent-group matching assumption or prove that these summaries cause Q7.

## K-Means — descriptive scenarios

K-Means++ uses ten initializations, median numeric imputation, standardization and one-hot nominal fields. K=2–5 is compared by sampled silhouette for baseline/integrated; linked-vs-unlinked is fixed to K=2. Davies–Bouldin is reported as a diagnostic. These are unsupervised profile explorations, so supervised accuracy/recall are not applicable.

| Experiment | Scenario rows | Youths | Features | K | Silhouette | Davies–Bouldin | Cluster sizes (rows) |
|---|---:|---:|---|---:|---:|---:|---|
| `all_rows_baseline` | 23,553 | 10,047 | 3 columns | 2 | 0.346 | 1.413 | 20602, 2951 |
| `linked_vs_unlinked_k2` | 23,553 | 10,047 | 7 columns | 2 | 0.476 | 1.153 | 6015, 17538 |
| `priority2_integrated` | 16,490 | 3,724 | 35 columns | 5 | 0.090 | 2.730 | 2298, 3992, 2598, 998, 6604 |

### Cluster descriptions

| Experiment | Cluster | Rows | Distinct youths in cluster | Fully linked rows | Mean youth hours |
|---|---:|---:|---:|---:|---:|
| `all_rows_baseline` | 0 | 20,602 | 8,176 | 73.44% | 2.14 |
| `all_rows_baseline` | 1 | 2,951 | 1,871 | 46.09% | 7.13 |
| `linked_vs_unlinked_k2` | 0 | 6,015 | 6,015 | 0.00% | 3.30 |
| `linked_vs_unlinked_k2` | 1 | 17,538 | 4,032 | 94.02% | 2.59 |
| `priority2_integrated` | 0 | 2,298 | 586 | 100.00% | 2.60 |
| `priority2_integrated` | 1 | 3,992 | 1,246 | 100.00% | 2.56 |
| `priority2_integrated` | 2 | 2,598 | 2,598 | 100.00% | 2.44 |
| `priority2_integrated` | 3 | 998 | 220 | 100.00% | 2.76 |
| `priority2_integrated` | 4 | 6,604 | 1,731 | 100.00% | 2.70 |

`all_rows_baseline` includes every V1 scenario, including youths repeated across rows. `linked_vs_unlinked_k2` also uses the four match flags as input, so separation by linkage largely reflects the supplied flags; it is not an independently discovered ground truth. `priority2_integrated` uses fully matched rows, including neutral Q7 because clustering does not train on Q7. Cluster IDs are arbitrary; Q7 counts are descriptive and are calculated after assignment.

## Frontend and local LLM

The Streamlit **Machine Learning** page reads the current local audit, displays six-model metrics and matrices, and runs a selected fitted pipeline on a hypothetical input scenario. The **Youth Clusters** page reads the three current K-Means profiles. The **EDA Report** shows this report; historical SQL Gold descriptions are separately marked. The local Ollama endpoint receives aggregate model results and, on request, the hypothetical prediction with its probabilities. It is instructed to explain evidence and limitations; it does not train or alter predictions.

## Reproduction and limits

```powershell
python backend/src/model/final_mart_prediction/training/train_final_mart_v1.py --algorithm all
python backend/src/model/youth_clustering/final_v1_kmeans.py
python backend/src/model/final_mart_prediction/testing_evaluation/build_final_report.py
```

The local CSV and fitted `.joblib` artifacts stay outside Git. Scores can change with another export or split. Gold validation and current SQL Server counts require a separate database check. The independent source-group matching is a course-level analytical construction, not a verified person-to-person join; claims about individual cognition, loneliness or causal effects are unsupported.
