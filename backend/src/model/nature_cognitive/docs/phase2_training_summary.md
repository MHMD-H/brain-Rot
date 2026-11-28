# Phase 2 K-Means Training Summary — Mart 4 & Mart 5

> **Strict Leakage Guard:** Person-level 80/20 splits (`random_state=42`) were created independently per mart. All preprocessing (`SimpleImputer`, `Normalizer(norm="l2")`, and `PCA(n_components=2)` for Mart 5) and `KMeans` (`n_init=20`, `max_iter=300`, `random_state=42`) were fit on the **training split only**. Test splits are saved untouched in `data/splits/` until Phase 3.

---

## Mart 4 — Mendeley Age 18 (`mendeley_kmeans`)
- **Sample Size:** Total = **47** (Train = **37**, Untouched Test = **10**)
- **Preprocessing:** `SimpleImputer(strategy='median') + Normalizer(norm='l2')`
- **Small Sample Caveat:** Age-18 Mendeley cohort is small (total n=47, train n=37, untouched test n=10). L2 normalization + dropping low-variance RSPAN improved separation; still treat clusters cautiously alongside descriptive analysis.
- **Selected Variant:** `core_2_no_rspan` (Did adding NASA-TLX workload help over Core 3? **No**)
- **Final Feature List:** `social_media_hours, cognitive_reflection_crt_score`
- **Selected K:** **2** | **Train Silhouette:** **0.6607** | **Cluster Sizes:** `{'cluster_0': 22, 'cluster_1': 15}`
- **Usefulness Assessment:** `kmeans_considered_useful = True`
- **Saved Pipeline:** `artifacts\mendeley_kmeans.joblib`

### Variant A — Core 3 Features (`social_media_hours`, `working_memory_rspan_score`, `cognitive_reflection_crt_score`)
| K | Train Silhouette | Train Inertia | Cluster Sizes | Sensible Sizes (>=5)? |
|---:|---:|---:|---|---|
| 2 | 0.5566 | 2.7291 | cluster_0: 22, cluster_1: 15 | Yes |
| 3 | 0.5826 | 1.3645 | cluster_0: 22, cluster_1: 14, cluster_2: 1 | No |
| 4 | 0.4868 | 0.9173 | cluster_0: 13, cluster_1: 10, cluster_2: 1, cluster_3: 13 | No |

### Variant B — Core 3 + NASA-TLX Workload (`+ perceived_task_workload_score`)
| K | Train Silhouette | Train Inertia | Cluster Sizes | Sensible Sizes (>=5)? |
|---:|---:|---:|---|---|
| 2 | 0.8949 | 0.0486 | cluster_0: 36, cluster_1: 1 | No |
| 3 | 0.4517 | 0.0267 | cluster_0: 7, cluster_1: 1, cluster_2: 29 | No |
| 4 | 0.3879 | 0.0177 | cluster_0: 16, cluster_1: 1, cluster_2: 19, cluster_3: 1 | No |

### Variant C — Pruned 2 Features (`social_media_hours`, `cognitive_reflection_crt_score` — Low-Variance RSPAN Excluded)
| K | Train Silhouette | Train Inertia | Cluster Sizes | Sensible Sizes (>=5)? |
|---:|---:|---:|---|---|
| 2 | 0.6607 | 1.7082 | cluster_0: 22, cluster_1: 15 | Yes |
| 3 | 0.6870 | 0.8009 | cluster_0: 22, cluster_1: 14, cluster_2: 1 | No |
| 4 | 0.7051 | 0.3993 | cluster_0: 13, cluster_1: 13, cluster_2: 1, cluster_3: 10 | No |

---

## Mart 5 — Interruption Experiment (`experiment_kmeans`)
- **Sample Size:** Total = **60** participants (Train = **48**, Untouched Test = **12**; both `LD` and `PM` task deltas stay in the same split per participant)
- **Preprocessing:** `SimpleImputer(strategy='median') + Normalizer(norm='l2') + PCA(n_components=2)`
- **Feature List:** `ld_accuracy_delta, ld_mean_rt_delta_seconds, pm_accuracy_delta, pm_mean_rt_delta_seconds`
- **Excluded from Training:** `interrupt_group` (held aside for Phase 3 cluster description only)
- **Selected K:** **3** | **Train Silhouette:** **0.6122** | **Cluster Sizes:** `{'cluster_0': 21, 'cluster_1': 14, 'cluster_2': 13}`
- **Saved Pipeline:** `artifacts\experiment_kmeans.joblib`

### Tested K Results (Train Only)
| K | Train Silhouette | Train Inertia | Cluster Sizes | Sensible Sizes (>=5)? |
|---:|---:|---:|---|---|
| 2 | 0.4755 | 20.5555 | cluster_0: 33, cluster_1: 15 | Yes |
| 3 | 0.6122 | 7.2608 | cluster_0: 21, cluster_1: 14, cluster_2: 13 | Yes |
| 4 | 0.5637 | 4.8498 | cluster_0: 12, cluster_1: 14, cluster_2: 10, cluster_3: 12 | Yes |
