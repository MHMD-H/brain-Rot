# Phase 3 Held-Out Test Evaluation — Mart 4 & Mart 5

> **Evaluation Protocol:** Saved Phase 2 pipelines (`imputer` + `StandardScaler` + `KMeans`) were applied to held-out people **without refitting** any component on test rows. Because K-means is unsupervised and has no ground-truth class labels, classification accuracy and F1 are **not** used.

---

## Mart 4 — Mendeley Age 18 (`mendeley_kmeans`)

### Test Results Summary
| Metric | Value |
|---|---|
| Train / Test Respondents | 37 train / **10 test** *(small test sample)* |
| Selected K | 2 |
| Test Silhouette Score *(higher is better)* | 0.0996 |
| Test Davies–Bouldin Score *(lower is better)* | 1.7843 |
| Features Used | `social_media_hours, working_memory_rspan_score, cognitive_reflection_crt_score` |



### Held-Out Cluster Sizes & Typical Feature Values (Original Units)
| Cluster | Test Respondents (%) | Social Media Hours/Day | Working Memory (RSPAN, 0–1) | Cognitive Reflection (CRT, 0–3) |
|---|---:|---|---|---|
| Cluster 0 | 4 (40.0%) | med 4.00 (mean 4.00) | med 0.97 (mean 0.94) | med 2.50 (mean 2.50) |
| Cluster 1 | 6 (60.0%) | med 4.50 (mean 6.50) | med 0.96 (mean 0.92) | med 1.00 (mean 1.00) |

**Plain-Language Description:** On the 10 held-out age-18 respondents, the saved K=2 model achieved Silhouette = 0.0996 and Davies–Bouldin = 1.7843. Cluster 0 (n=4, 40.0%) has typical daily social-media use of 4.0 hrs (mean 4.0), working memory RSPAN median 0.97, and CRT reflection median 2.5 (mean 2.50); Cluster 1 (n=6, 60.0%) has typical daily social-media use of 4.5 hrs (mean 6.5), working memory RSPAN median 0.96, and CRT reflection median 1.0 (mean 1.00). Because the held-out sample is very small (n=10), these patterns are exploratory and cannot be generalized broadly.

---

## Mart 5 — Interruption Experiment (`experiment_kmeans`)

### Test Results Summary
| Metric | Value |
|---|---|
| Train / Test Participants | 48 train / **12 test** *(unique participants; never counting 2 tasks as 2 people)* |
| Selected K | 2 |
| Test Silhouette Score *(higher is better)* | Not Applicable (N/A) |
| Test Davies–Bouldin Score *(lower is better)* | Not Applicable (N/A) |
| Features Used | `ld_accuracy_delta, ld_mean_rt_delta_seconds, pm_accuracy_delta, pm_mean_rt_delta_seconds` |

> **Metric Note:** Not applicable: the held-out test set produced only 1 nonempty cluster (at least 2 nonempty clusters are required to compute Silhouette and Davies–Bouldin scores).

### Held-Out Cluster Sizes, Typical Task Changes (Original Units) & Interruption Groups
| Cluster | Test Participants (%) | LD Accuracy Delta | LD Mean RT Delta (s) | PM Accuracy Delta | PM Mean RT Delta (s) | Interruption Group Counts *(descriptive only)* |
|---|---:|---|---|---|---|---|
| Cluster 0 | 12 (100.0%) | med -0.003 (mean +0.000) | med -0.009 (mean -0.026) | med +0.071 (mean +0.066) | med -0.109 (mean -0.069) | rest: 4, twitter: 6, youtube: 2 |
| Cluster 1 | 0 (0.0%) | Empty | Empty | Empty | Empty | — |

**Plain-Language Description:** Only 1 nonempty cluster appeared among the 12 held-out participants, so cluster separation metrics are not applicable.
