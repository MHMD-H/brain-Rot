# Phase 3 Held-Out Test Evaluation — Mart 4 & Mart 5

> **Evaluation Protocol:** Saved Phase 2 pipelines (`SimpleImputer` + `Normalizer(norm="l2")` + optional `PCA(n_components=2)` + `KMeans`) were applied to held-out people **without refitting** any component on test rows. Because K-means is unsupervised and has no ground-truth class labels, classification accuracy and F1 are **not** used.

---

## Mart 4 — Mendeley Age 18 (`mendeley_kmeans`)

### Test Results Summary
| Metric | Value |
|---|---|
| Train / Test Respondents | 37 train / **10 test** *(small test sample)* |
| Preprocessing | `SimpleImputer(strategy='median') + Normalizer(norm='l2')` |
| Selected K | 2 |
| Test Silhouette Score *(higher is better)* | 0.5399 |
| Test Davies–Bouldin Score *(lower is better)* | 0.5099 |
| Features Used | `social_media_hours, cognitive_reflection_crt_score` |



### Held-Out Cluster Sizes & Typical Feature Values (Original Units)
| Cluster | Test Respondents (%) | Social Media Hours/Day | Working Memory (RSPAN, 0–1; descriptive only) | Cognitive Reflection (CRT, 0–3) |
|---|---:|---|---|---|
| Cluster 0 | 5 (50.0%) | med 5.00 (mean 8.00) | med 0.95 (mean 0.93) | med 1.00 (mean 1.20) |
| Cluster 1 | 5 (50.0%) | med 3.00 (mean 3.00) | med 0.97 (mean 0.93) | med 2.00 (mean 2.00) |

**Plain-Language Description:** On the 10 held-out age-18 respondents, the saved K=2 model achieved Silhouette = 0.5399 and Davies–Bouldin = 0.5099. Cluster 0 (n=5, 50.0%) has typical daily social-media use of 5.0 hrs (mean 8.0), CRT reflection median 1.0 (mean 1.20), descriptive RSPAN median 0.95; Cluster 1 (n=5, 50.0%) has typical daily social-media use of 3.0 hrs (mean 3.0), CRT reflection median 2.0 (mean 2.00), descriptive RSPAN median 0.97. Because the held-out sample is small (n=10), these patterns remain exploratory and should be paired with descriptive analysis.

---

## Mart 5 — Interruption Experiment (`experiment_kmeans`)

### Test Results Summary
| Metric | Value |
|---|---|
| Train / Test Participants | 48 train / **12 test** *(unique participants; never counting 2 tasks as 2 people)* |
| Preprocessing | `SimpleImputer(strategy='median') + Normalizer(norm='l2') + PCA(n_components=2)` |
| Selected K | 3 |
| Test Silhouette Score *(higher is better)* | 0.6160 |
| Test Davies–Bouldin Score *(lower is better)* | 0.3526 |
| Features Used | `ld_accuracy_delta, ld_mean_rt_delta_seconds, pm_accuracy_delta, pm_mean_rt_delta_seconds` |



### Held-Out Cluster Sizes, Typical Task Changes (Original Units) & Interruption Groups
| Cluster | Test Participants (%) | LD Accuracy Delta | LD Mean RT Delta (s) | PM Accuracy Delta | PM Mean RT Delta (s) | Interruption Group Counts *(descriptive only)* |
|---|---:|---|---|---|---|---|
| Cluster 0 | 9 (75.0%) | med +0.013 (mean +0.006) | med -0.003 (mean -0.028) | med +0.071 (mean +0.088) | med -0.126 (mean -0.143) | rest: 2, twitter: 5, youtube: 2 |
| Cluster 1 | 1 (8.3%) | med -0.019 (mean -0.019) | med -0.096 (mean -0.096) | med -0.077 (mean -0.077) | med -0.033 (mean -0.033) | rest: 1 |
| Cluster 2 | 2 (16.7%) | med -0.016 (mean -0.016) | med +0.018 (mean +0.018) | med +0.036 (mean +0.036) | med +0.251 (mean +0.251) | rest: 1, twitter: 1 |

**Plain-Language Description:** On the 12 held-out participants (each counted once across both LD and PM tasks), the saved K=3 model achieved Silhouette = 0.6160 and Davies–Bouldin = 0.3526. Cluster 0 (n=9 participants, 75.0%) shows typical LD change of +0.013 accuracy / -0.003s RT and PM change of +0.071 accuracy / -0.126s RT (assigned interruption groups: rest=2, twitter=5, youtube=2); Cluster 1 (n=1 participants, 8.3%) shows typical LD change of -0.019 accuracy / -0.096s RT and PM change of -0.077 accuracy / -0.033s RT (assigned interruption groups: rest=1); Cluster 2 (n=2 participants, 16.7%) shows typical LD change of -0.016 accuracy / +0.018s RT and PM change of +0.036 accuracy / +0.251s RT (assigned interruption groups: rest=1, twitter=1). Interruption-group labels were excluded from training and reflect experimental assignment only, not favorite platform.
