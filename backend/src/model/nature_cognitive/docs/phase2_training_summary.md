# Phase 2 K-Means Training Summary — Mart 4 & Mart 5

> **Strict Leakage Guard:** Person-level 80/20 splits (`random_state=42`) were created independently per mart. Median imputation, `StandardScaler`, and `KMeans` (`n_init=10`, `max_iter=300`, `random_state=42`) were fit on the **training split only**. Test splits are saved untouched in `data/splits/` until Phase 3.

---

## Mart 4 — Mendeley Age 18 (`mendeley_kmeans`)
- **Sample Size:** Total = **47** (Train = **37**, Untouched Test = **10**)
- **Small Sample Caveat:** Age-18 Mendeley cohort is small (total n=47, train n=37, untouched test n=10). Treat clusters cautiously and keep descriptive analysis.
- **Selected Variant:** `core_3` (Did adding NASA-TLX workload help? **No**)
- **Final Feature List:** `social_media_hours, working_memory_rspan_score, cognitive_reflection_crt_score`
- **Selected K:** **2** | **Train Silhouette:** **0.3706** | **Cluster Sizes:** `{'cluster_0': 17, 'cluster_1': 20}`
- **Usefulness Assessment:** `kmeans_considered_useful = True`
- **Saved Pipeline:** `artifacts\mendeley_kmeans.joblib`

### Variant A — Core 3 Features (`social_media_hours`, `working_memory_rspan_score`, `cognitive_reflection_crt_score`)
| K | Train Silhouette | Train Inertia | Cluster Sizes | Sensible Sizes (>=5)? |
|---:|---:|---:|---|---|
| 2 | 0.3706 | 78.68 | cluster_0: 17, cluster_1: 20 | Yes |
| 3 | 0.3900 | 49.56 | cluster_0: 20, cluster_1: 16, cluster_2: 1 | No |
| 4 | 0.4290 | 29.00 | cluster_0: 2, cluster_1: 19, cluster_2: 1, cluster_3: 15 | No |

### Variant B — Core 3 + NASA-TLX Workload (`+ perceived_task_workload_score`)
| K | Train Silhouette | Train Inertia | Cluster Sizes | Sensible Sizes (>=5)? |
|---:|---:|---:|---|---|
| 2 | 0.2629 | 115.48 | cluster_0: 25, cluster_1: 12 | Yes |
| 3 | 0.2625 | 86.62 | cluster_0: 1, cluster_1: 22, cluster_2: 14 | No |
| 4 | 0.2991 | 61.86 | cluster_0: 15, cluster_1: 2, cluster_2: 1, cluster_3: 19 | No |

---

## Mart 5 — Interruption Experiment (`experiment_kmeans`)
- **Sample Size:** Total = **60** participants (Train = **48**, Untouched Test = **12**; both `LD` and `PM` task deltas stay in the same split per participant)
- **Feature List:** `ld_accuracy_delta, ld_mean_rt_delta_seconds, pm_accuracy_delta, pm_mean_rt_delta_seconds`
- **Excluded from Training:** `interrupt_group` (held aside for Phase 3 cluster description only)
- **Selected K:** **2** | **Train Silhouette:** **0.3036** | **Cluster Sizes:** `{'cluster_0': 35, 'cluster_1': 13}`
- **Saved Pipeline:** `artifacts\experiment_kmeans.joblib`

### Tested K Results (Train Only)
| K | Train Silhouette | Train Inertia | Cluster Sizes | Sensible Sizes (>=5)? |
|---:|---:|---:|---|---|
| 2 | 0.3036 | 140.91 | cluster_0: 35, cluster_1: 13 | Yes |
| 3 | 0.2280 | 111.54 | cluster_0: 17, cluster_1: 13, cluster_2: 18 | Yes |
| 4 | 0.2439 | 91.52 | cluster_0: 15, cluster_1: 10, cluster_2: 18, cluster_3: 5 | Yes |
