# All matched scenario rows: three-label Q7 experiment

This run uses every fully matched scenario row of the **gender-aware local
final-mart reconstruction**. The 3,668 youths contribute 16,278 rows:
967 youths have 2 rows, 931 have 4, and 1,770 have 6. It reuses exactly the
previous 2,934 training / 734 test youth IDs: 13,042 training rows and 3,236
test rows. Three-fold CV is stratified on the original five Q7 categories
**at the youth level** and keeps all rows of any youth within one fold.

For each youth, test probabilities from their scenario rows are averaged and
classified once. This youth-level metric is primary; the row-level metric
counts scenarios and is diagnostic only. Training itself uses unweighted
scenario rows, so youths with more linked scenarios exert more influence.
The same priority-2 features, ordinal spline, numeric imputation, scale policy
and hyperparameter choices are used as in the earlier experiment. CV selects
hyperparameters by youth-level macro F1.

| Model | Features | Repeated rows: youth macro F1 / accuracy | One row per youth: macro F1 / accuracy | Repeated rows: row macro F1 |
| --- | --- | ---: | ---: | ---: |
| Ordinal Logistic | Youth Q4/Q6a/Q6b/Q10 | 0.477 / 48.0% | 0.468 / 47.1% | 0.456 |
| Ordinal Logistic | + independent source summaries | 0.479 / 48.1% | 0.473 / 47.7% | 0.460 |
| OGBoost | Youth Q4/Q6a/Q6b/Q10 | 0.479 / 48.9% | 0.498 / 50.5% | 0.463 |
| OGBoost | + independent source summaries | 0.496 / 50.1% | 0.489 / 49.6% | 0.473 |
| CatBoost | Youth Q4/Q6a/Q6b/Q10 | 0.510 / 51.8% | **0.519 / 52.3%** | 0.491 |
| CatBoost | + independent source summaries | 0.503 / 51.4% | 0.515 / 52.3% | 0.490 |

For the repeated youth-only CatBoost, test supports are 266 positive, 260
neutral and 208 negative; recalls are 0.632, 0.481 and 0.418 respectively.
Against the **same** test youths and feature set, the paired bootstrap 95%
interval for repeated-minus-one-row macro F1 is [-0.029, 0.014] for youth-only
CatBoost. All six model/feature-set intervals include zero; this experiment
provides no clear improvement from keeping scenario rows for training.
All fitted Ordinal Logistic models in this run converged.

The source is the local reconstructed Gold export, SHA-256
`b1869ed5b5b7132c5efe472d5a8911bde1af2554f8ad0f1acf8ce23b1e9a373f`.
SQL Server was not reachable, so the updated Gold view has not been executed
or reconciled. Mendeley/experiment summaries describe independent people;
repeated scenario rows are **not** additional youth respondents. Complete
fold results, class metrics, paired intervals, fitted models and split IDs are
under ignored `output_priority2_repeated_rows/`.
