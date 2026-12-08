# Priority 2: Q6b and Q10 multi-select indicators (8 December 2026)

The final mart now exposes ten `youth_q6b_*_selected` indicators for further
social-media reasons and thirteen `youth_q10_*_selected` indicators for
experiences seen or experienced in the preceding three months. Each retains
the youth respondent as its grain: source `1`/`Selected` becomes 1, source
`0`/`Not Selected` becomes 0, and any other source answer becomes NULL.
Source metadata identifies `q6b_10` as "Don't know". Item-specific Q10
wording is not verified in the existing catalog; interpret each field by its
source item code and do not assign an invented description. `Q7` remains the
outcome and is excluded from predictors. These are contemporaneous answers;
their association with `Q7` is not causal evidence.

This experiment adds all 23 indicator fields to the first feature group. The
`priority1_integrated` and `priority2_integrated` variants also add the seven
independent source-group summary features. Nominal answers and binary flags
use one-hot encoding with a distinct missing category; continuous features
use training-fold median imputation. Ordinal Logistic scales continuous
features and applies a spline to social-media hours. The tree models use
unscaled continuous values. All preprocessing is fitted within CV folds.

The local source reconstruction contains 30,543 scenario rows and 10,047
distinct youths. The 23 source answers have zero missing values in this
export. Eligibility and the youth-disjoint 3,441 train / 861 test split are
identical to the first group's three-label run (`split_ids.local.json`
compared exactly). The test supports are positive 307, neutral 308,
negative 246. Three-fold CV chose hyperparameters using training youths only.

| Model | Priority 1 test macro F1 | Priority 2 test macro F1 | Change | Priority 2 accuracy |
| --- | ---: | ---: | ---: | ---: |
| Ordinal Logistic | 0.458 | 0.485 | +0.028 | 0.489 |
| OGBoost | 0.470 | 0.468 | -0.002 | 0.473 |
| CatBoost | 0.476 | 0.503 | +0.028 | 0.505 |

The corresponding `priority2_integrated` test macro F1 scores are 0.472,
0.469, and 0.498, versus 0.457, 0.459, and 0.474 with priority 1 integrated
features. However, the refitted integrated Ordinal Logistic model reported
`converged_=False` after 500 optimizer iterations; treat its 0.472 as
provisional. The three priority 2 *nonintegrated* models and the priority 1
Ordinal Logistic comparison converged where applicable.

The paired-bootstrap 95% intervals for the *nonintegrated* change in test
macro F1 are [-0.009, 0.064] for Ordinal Logistic, [-0.038, 0.036] for
OGBoost, and [-0.007, 0.061] for CatBoost. Each includes zero: the observed
gains are promising, not established as reliable across resamples. The best
observed CatBoost test recall is 0.596 positive, 0.425 neutral, and 0.492
negative. CV and test details, class metrics, model files, source provenance,
and split IDs reside in the ignored `output_priority2_three_class/` folder.

The input is a *local reconstruction* of the historical final-mart export,
joined to the ZA9166 youth CSV on the unique source ID. Its SHA-256 is
`215e42feb142ee0655e5b37919a147ed2edc089fb06e238eec377074a9585b8e`.
SQL Server was unavailable, so the updated Gold views have not been executed
or reconciled against this export. The matched parent, UKHLS, Mendeley, and
interruption summaries are from independent respondents and must not be
described as direct measurements of these youths.
