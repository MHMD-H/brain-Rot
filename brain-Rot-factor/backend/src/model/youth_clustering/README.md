# FL579 youth clustering

## Multi-feature Factor pipeline (`train_factor.py` — recommended)

Run `python backend/src/model/youth_clustering/train_factor.py --path <final-mart.csv>`.
This fixes naive multi-feature clustering failures on `final-mart.csv`:
- Deduplicates strictly to one row per youth (`fl579_youth_mart_id`) before splitting.
- Excludes age-18-only `mendeley_*` and `interruption_*` columns so ages 16, 17, and 18 are retained without collapsing to age 18.
- Applies `LogWinsorScaler` (training 98th-percentile cap + `log1p` + `StandardScaler`), `CountryBehaviorEncoder` (training-only smoothed country usage stats instead of 27 sparse OHE columns), `BlockEnergyScaler`, and `PCA(n_components=2)`.
- Saves aggregate `output/factor_multifeature/cluster_summary.json` (displayed in the Streamlit Youth Clusters page under **Multi-feature Factor (PCA)**).

## Simple all-youth pipeline (legacy default page)

Run `python backend/src/model/youth_clustering/train_simple.py`. This reads the final-mart CSV, marks rows with both Mendeley and interruption matches, and keeps **one row per youth**. The two Mendeley measures that vary across matched scenarios are averaged per youth. It includes **all 10,047 youths**: 4,932 linked and 5,115 unlinked. Linked status is reported within each cluster, not used as a training feature. Unlinked Mendeley values are filled with medians fitted on training youths only, so those filled values must not be interpreted as measured cognitive scores.

The seven features are school-day social-media hours, parent-group perceived impact, UKHLS-group loneliness, Mendeley-group CRT and Reading Span, country and gender. The small scikit-learn pipeline imputes missing values, scales numbers, one-hot encodes categories, and tries K=2…10 using K-Means++. It chooses K with training Silhouette, then reports held-out Silhouette and Davies–Bouldin. The current export selected **K=2**, with train Silhouette **0.384** and held-out Silhouette **0.387**. The groups are not cleanly divided by link status: one contains all 5,115 unlinked youths plus 4,026 linked youths, and the other contains 906 linked youths. See the new default Youth Clusters page view and the ignored local `output/simple_all_youth/report.json` and `pipeline.joblib`.

## Earlier comparisons

The linked-youth model is split into named files under `comparisons/matched/`:

| File | Purpose |
| --- | --- |
| `config.py` | Feature lists, source groups, Q7 labels and output location. |
| `data.py` | Read and validate the Gold export; combine matched scenarios into one row per youth. |
| `preprocessing.py` | Impute, scale and encode training features. |
| `training.py` | Split by youth, try K values, evaluate and save the selected model. |
| `reporting.py` | Calculate scores and aggregate cluster descriptions. |

`comparisons/train_matched.py` remains the short command-line entry point. The all-youth pipeline stays in `train_simple.py`; the historical all-column comparison stays in `comparisons/train_all_columns_baseline.py`. Tests are under `tests/`.

Run from the repository root:

```powershell
python -m pip install -r backend/src/preprocessing/requirements.txt
python backend/src/model/youth_clustering/comparisons/train_matched.py
python backend/src/model/youth_clustering/comparisons/train_matched.py --unique-youth
python backend/src/model/youth_clustering/comparisons/train_all_columns_baseline.py
```

The input defaults to `C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv`; use `--path` to select another export. The model selects rows where both `mendeley_matched=1` and `interruption_matched=1`. In the current export, this is **25,428 matched rows from 4,932 distinct FL579 youths, all age 18**. The remaining 5,115 mart rows are described as uncovered by those sources and are not used in this run.

The focused run uses exactly seven selected features: youth school-day social-media hours; parent-group perceived impact; UKHLS-group loneliness; Mendeley-group CRT and Reading Span; FL579 youth country and gender. The five numeric measures are median-imputed and standardized within four source blocks, each weighted by `1/sqrt(number of measures)`. Country and gender are one-hot encoded with a combined block weight of 0.5, so their categories contribute without dominating the numeric distances. Interruption response time and accuracy change, CRT tier, task code, match flags, source counts, age (constant at 18), the derived hour band, and response-time thresholds are descriptive only. IDs and youth Q7 are excluded from training.

The code makes an 80/20 split of **respondent IDs**, keeping every matched row from a respondent in the same split. It searches K=2…10 for this fixed feature set on training rows with `KMeans(init="k-means++", n_init=20, random_state=42)`. Each row receives inverse-multiplicity fit weight so a youth with six matched rows contributes the same total fit weight as a youth with one. The preprocessing pipeline fits medians, standardization and one-hot categories on training data only. The held-out rows are transformed and assigned once after K selection. Silhouette selects among training candidates, subject to the documented minimum distinct-youth cluster size; Davies–Bouldin breaks ties.

Local, ignored outputs in `output/` are `youth_kmeans_pipeline.joblib` and aggregate-only `cluster_summary.json`. The preserved original all-column run has its own script and writes `output/all_column_baseline/baseline_kmeans_pipeline.joblib` and `baseline_summary.json`. The Streamlit Youth Clusters page has a selector for all three runs. Do not load a joblib file from an untrusted source. The JSON includes a CSV SHA-256 digest, tested grid, real train/test metrics, and aggregate cluster profiles; it contains no respondent IDs or individual survey rows.

The `--unique-youth` run keeps the same 4,932 matched youths but collapses 25,428 matched mart rows to **one row per FL579 youth before splitting**. Stable youth, parent and UKHLS fields are retained once. CRT, Reading Span and interruption measures that vary across matched scenarios are averaged within youth; CRT tier and interruption task are marked `Multiple` when they vary. These averages summarize the mart's group matches and are **not individual cognitive test scores**. This run uses eleven features: the original seven plus parent screen hours, UKHLS GHQ, interruption post response time and interruption accuracy change. It searches K=2…10, trains on 3,945 youths and holds out 987. It writes a separate `output/unique_youth/` pipeline and aggregate report. The Streamlit page has this view alongside the all-youth, matched-scenario and original two-cluster views.

On the current export, the linked one-row run selected **K=7** with train Silhouette **0.397** and held-out Silhouette **0.404**. Its earlier seven-feature version selected K=10 with train 0.399 and held-out 0.394; the small score change does not by itself prove better behavioral groups. The one-row and repeated-scenario runs have different grains, so their scores must be interpreted with that difference visible.

The grain is **one FL579 youth × matched CRT group × interruption task**, not one distinct person. For the course analysis, group-matched measures are treated as one integrated analytical record; the join cannot verify a common person identity across source studies. On the current export, the focused run selected K=3: train Silhouette 0.312 and held-out Silhouette 0.310. The prior seven-numeric-feature run had 0.314 and 0.315 respectively on the same matched cohort; the new selection did not improve separation. The preserved original all-column run uses all 30,543 mart rows and selects K=2: train Silhouette 0.409 and held-out Silhouette 0.406. Its split is largely match presence (5,115 unmatched versus 25,428 matched rows). Baseline scores are not directly comparable because the cohorts and feature spaces differ. These are internal separation scores, not prediction accuracy or proof of distinct behavior. Some youths contribute to more than one cluster through different matched rows. Q7 is a perceived impact, not a diagnosis. The local CSV has not been reconciled with the live SQL Server view.
