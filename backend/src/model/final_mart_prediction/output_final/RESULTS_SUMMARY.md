# Brain-Rot Final Analysis Report

All supervised metrics are evaluated once on a strictly held-out youth-disjoint test set. Brackets report 95% bootstrap confidence intervals. Models are **K-Means**, **Ordinal Logistic Regression**, **Random Forest**, and **XGBoost** (+ majority-class Dummy baseline). Results represent predictive associations, not causation.

## PRIMARY: all youths with a Q7 answer, Low (Q7 1-2) vs High (Q7 3-5)

- **Cohort:** train = `7,607` youths, test = `1,902` youths (no shared youth IDs)
- **Class support:** {'Low': 4319, 'High': 5190}
- **Dummy majority-class baseline:** Accuracy = **54.57%**, AUC = `0.500`

### Best Model per Feature Tier (Selected by Train CV Macro-F1)

| Tier | Selected Model | Accuracy [95% CI] | ROC-AUC [95% CI] | Macro-F1 |
| --- | --- | --- | --- | ---: |
| `A_basic` | Random Forest | 66.19% [0.642, 0.685] | 0.713 [0.692, 0.738] | 0.659 |
| `B_individual` | XGBoost | 72.56% [0.706, 0.746] | 0.796 [0.777, 0.817] | 0.724 |
| `C_integrated` | XGBoost | 72.50% [0.704, 0.745] | 0.795 [0.775, 0.817] | 0.723 |
| `D_with_opinions` | XGBoost | 81.97% [0.803, 0.835] | 0.893 [0.880, 0.907] | 0.816 |

### All Models Across Tiers

| Tier | Model | Accuracy [95% CI] | ROC-AUC [95% CI] | Macro-F1 |
| --- | --- | --- | --- | ---: |
| `A_basic` | Ordinal Logistic Regression | 67.03% [0.650, 0.695] | 0.717 [0.696, 0.741] | 0.662 |
| `A_basic` | Random Forest *(CV best)* | 66.19% [0.642, 0.685] | 0.713 [0.692, 0.738] | 0.659 |
| `A_basic` | XGBoost | 66.14% [0.641, 0.685] | 0.718 [0.697, 0.742] | 0.659 |
| `B_individual` | Ordinal Logistic Regression | 71.71% [0.699, 0.736] | 0.774 [0.754, 0.795] | 0.713 |
| `B_individual` | Random Forest | 73.40% [0.715, 0.756] | 0.800 [0.780, 0.821] | 0.730 |
| `B_individual` | XGBoost *(CV best)* | 72.56% [0.706, 0.746] | 0.796 [0.777, 0.817] | 0.724 |
| `C_integrated` | Ordinal Logistic Regression | 71.61% [0.696, 0.736] | 0.777 [0.756, 0.798] | 0.713 |
| `C_integrated` | Random Forest | 73.13% [0.713, 0.751] | 0.799 [0.780, 0.820] | 0.727 |
| `C_integrated` | XGBoost *(CV best)* | 72.50% [0.704, 0.745] | 0.795 [0.775, 0.817] | 0.723 |
| `D_with_opinions` | Ordinal Logistic Regression | 81.23% [0.795, 0.829] | 0.883 [0.868, 0.896] | 0.809 |
| `D_with_opinions` | Random Forest | 81.39% [0.797, 0.830] | 0.888 [0.874, 0.902] | 0.810 |
| `D_with_opinions` | XGBoost *(CV best)* | 81.97% [0.803, 0.835] | 0.893 [0.880, 0.907] | 0.816 |

**Main behavioral model (`C_integrated`, XGBoost):** Accuracy **72.50%** vs baseline `54.57%` (`+17.93%`), ROC-AUC **0.795**, Macro-F1 **0.723**.
**Sensitivity (`D_with_opinions`, XGBoost):** adding attitude/opinion questions (`Q4, Q5, Q8, Q9, Q12, Q13`) reaches **81.97%** (ROC-AUC **0.893**); treated strictly as sensitivity rather than usage evidence.
- **Shuffled-label sanity check (`C_integrated`):** Ordinal Logistic Regression: Acc=0.500, AUC=0.489, XGBoost: Acc=0.507, AUC=0.502

## EXTREME GROUPS: Q7 = 1 (Very positive) vs Q7 = 5 (Very negative)

- **Cohort:** train = `1,588` youths, test = `397` youths (no shared youth IDs)
- **Class support:** {'Positive': 1465, 'Negative': 520}
- **Dummy majority-class baseline:** Accuracy = **73.80%**, AUC = `0.500`

### Best Model per Feature Tier (Selected by Train CV Macro-F1)

| Tier | Selected Model | Accuracy [95% CI] | ROC-AUC [95% CI] | Macro-F1 |
| --- | --- | --- | --- | ---: |
| `A_basic` | Random Forest | 65.74% [0.612, 0.700] | 0.686 [0.629, 0.742] | 0.601 |
| `B_individual` | XGBoost | 82.87% [0.791, 0.865] | 0.870 [0.826, 0.907] | 0.748 |
| `C_integrated` | XGBoost | 83.88% [0.798, 0.874] | 0.878 [0.837, 0.913] | 0.801 |
| `D_with_opinions` | XGBoost | 93.70% [0.911, 0.960] | 0.982 [0.970, 0.992] | 0.920 |

### All Models Across Tiers

| Tier | Model | Accuracy [95% CI] | ROC-AUC [95% CI] | Macro-F1 |
| --- | --- | --- | --- | ---: |
| `A_basic` | Ordinal Logistic Regression | 63.22% [0.588, 0.675] | 0.670 [0.610, 0.733] | 0.590 |
| `A_basic` | Random Forest *(CV best)* | 65.74% [0.612, 0.700] | 0.686 [0.629, 0.742] | 0.601 |
| `A_basic` | XGBoost | 65.99% [0.617, 0.705] | 0.689 [0.626, 0.752] | 0.613 |
| `B_individual` | Ordinal Logistic Regression | 83.88% [0.805, 0.872] | 0.849 [0.801, 0.895] | 0.764 |
| `B_individual` | Random Forest | 82.12% [0.786, 0.859] | 0.867 [0.825, 0.904] | 0.760 |
| `B_individual` | XGBoost *(CV best)* | 82.87% [0.791, 0.865] | 0.870 [0.826, 0.907] | 0.748 |
| `C_integrated` | Ordinal Logistic Regression | 83.63% [0.804, 0.872] | 0.857 [0.814, 0.897] | 0.773 |
| `C_integrated` | Random Forest | 82.12% [0.783, 0.860] | 0.870 [0.830, 0.907] | 0.760 |
| `C_integrated` | XGBoost *(CV best)* | 83.88% [0.798, 0.874] | 0.878 [0.837, 0.913] | 0.801 |
| `D_with_opinions` | Ordinal Logistic Regression | 92.44% [0.899, 0.951] | 0.970 [0.954, 0.984] | 0.903 |
| `D_with_opinions` | Random Forest | 93.70% [0.912, 0.960] | 0.983 [0.972, 0.992] | 0.922 |
| `D_with_opinions` | XGBoost *(CV best)* | 93.70% [0.911, 0.960] | 0.982 [0.970, 0.992] | 0.920 |

**Main behavioral model (`C_integrated`, XGBoost):** Accuracy **83.88%** vs baseline `73.80%` (`+10.08%`), ROC-AUC **0.878**, Macro-F1 **0.801**.
**Sensitivity (`D_with_opinions`, XGBoost):** adding attitude/opinion questions (`Q4, Q5, Q8, Q9, Q12, Q13`) reaches **93.70%** (ROC-AUC **0.982**); treated strictly as sensitivity rather than usage evidence.
- **Shuffled-label sanity check (`C_integrated`):** Ordinal Logistic Regression: Acc=0.504, AUC=0.425, XGBoost: Acc=0.481, AUC=0.345

## Unsupervised K-Means Youth Profiles (Usage + Behavior Only, Q7 Excluded)

- **Selected K:** `4` (Silhouette = `0.142`, Seed Stability ARI = `0.998`)
- **Association with Q7 (`>= 3` high perceived impact):** overall `54.6%`, Chi-square `p = 1.07e-174`, Cramér's V = `0.291`

|   cluster |   youths |   social_media_h |   school_h |   messaging_h |   video_h |   gaming_h |   screen_weekday_h |   years_with_phone |    age |   mean_Q7 |   pct_high_impact |   n_with_Q7 |   share |
|----------:|---------:|-----------------:|-----------:|--------------:|----------:|-----------:|-------------------:|-------------------:|-------:|----------:|------------------:|------------:|--------:|
|         0 |     2663 |            3.159 |      1.722 |         1.843 |     1.841 |      1.71  |              5.602 |              6.544 | 17.567 |     3.215 |             0.764 |        2647 |   0.265 |
|         1 |     3869 |            1.404 |      1.389 |         1.081 |     1.195 |      1.166 |              4.008 |              3.832 | 17.113 |     2.452 |             0.443 |        3405 |   0.385 |
|         2 |     2634 |            4.973 |      4.221 |         4.444 |     4.291 |      4.322 |              7.527 |              4.698 | 17.333 |     2.403 |             0.432 |        2592 |   0.262 |
|         3 |      881 |            3.434 |      1.644 |         1.971 |     1.958 |      2.02  |              5.361 |              5.427 | 17.362 |     2.815 |             0.624 |         865 |   0.088 |

## Methodological Safeguards & Limitations

- One row per youth (`fl579_youth_mart_id`), with verified train/test respondent separation.
- `parent_avg_perceived_impact_ordinal`, IDs, and Q7 derivatives are strictly excluded.
- Multi-select item counts (`q1_count`, `q6b_count`, `q10_count`, `q11_count`) exclude the exclusive 'None / Don't know' bit.
- Cross-sectional self-reported data: associations only, not causation.
- Parent, UKHLS, Mendeley, and experiment measures are group-level summaries, not individual youth measurements.
- Extreme study (`1` vs `5`) characterizes polarized responders and has a ~73.8% majority baseline.

