# Final Q7 binary evaluation: repeated scenario rows

Source: the gender-aware **local reconstruction** of the 55-column Gold final
mart. Of its fully matched youths, original Q7 `3` (neutral, 1,301 youths) and
56 missing/other targets are excluded. The remaining 2,367 youths contribute
10,526 scenario rows. All are age 18 because the matched Mendeley survey
supports age 18 only. This is a two-class sensitivity experiment, not a
directly comparable improvement over the earlier three-class task.

`baseline` is youth social-media hours, country and gender (3 predictors).
`priority2_integrated` adds youth Q4_2 and Q6a, ten Q6b indicators, thirteen
Q10 indicators, and seven numeric summaries: parent total-screen hours;
UKHLS loneliness and GHQ; Mendeley CRT and RSPAN; interruption post-task
reaction time and accuracy delta (35 predictors total). Age, source counts,
join flags, CRT tier and interruption task code are not predictors. The
three previously fitted models are evaluated on their existing youth-disjoint
test split; XGBoost is trained with the same split and youth-disjoint CV.

Q7 original 1/2 = Positive; 4/5 = Negative. Neutral (3) excluded.
8400 training rows / 1893 youths; 2126 test rows / 474 youths.
All four models use the same youth-disjoint split and youth-disjoint CV.

Primary metrics: one vote per youth after averaging its scenario probabilities.
Row metrics count all repeated scenario rows; row count is not the number of people.

| Model | Features | Youth accuracy | Youth macro F1 | Positive recall | Negative recall | Macro recall | Row accuracy | Row macro F1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ordinal_logistic | baseline | 0.616 | 0.602 | 0.718 | 0.486 | 0.602 | 0.607 | 0.586 |
| ordinal_logistic | priority2_integrated | 0.713 | 0.702 | 0.808 | 0.591 | 0.700 | 0.704 | 0.688 |
| ogboost | baseline | 0.614 | 0.593 | 0.748 | 0.442 | 0.595 | 0.594 | 0.561 |
| ogboost | priority2_integrated | 0.700 | 0.686 | 0.816 | 0.553 | 0.684 | 0.690 | 0.671 |
| xgboost | baseline | 0.635 | 0.620 | 0.741 | 0.500 | 0.620 | 0.623 | 0.602 |
| xgboost | priority2_integrated | 0.700 | 0.687 | 0.808 | 0.562 | 0.685 | 0.690 | 0.673 |
| catboost | baseline | 0.608 | 0.586 | 0.744 | 0.433 | 0.589 | 0.588 | 0.557 |
| catboost | priority2_integrated | 0.707 | 0.692 | 0.823 | 0.558 | 0.691 | 0.710 | 0.693 |

## Confusion matrices

Rows = actual class; columns = predicted class. First matrix counts youths, second counts repeated scenario rows.

### ordinal_logistic / baseline

Youths:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 191 | 75 |
| Negative | 107 | 101 |

Rows:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 882 | 324 |
| Negative | 512 | 408 |

### ordinal_logistic / priority2_integrated

Youths:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 215 | 51 |
| Negative | 85 | 123 |

Rows:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 987 | 219 |
| Negative | 410 | 510 |

### ogboost / baseline

Youths:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 199 | 67 |
| Negative | 116 | 92 |

Rows:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 920 | 286 |
| Negative | 578 | 342 |

### ogboost / priority2_integrated

Youths:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 217 | 49 |
| Negative | 93 | 115 |

Rows:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 984 | 222 |
| Negative | 438 | 482 |

### xgboost / baseline

Youths:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 197 | 69 |
| Negative | 104 | 104 |

Rows:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 906 | 300 |
| Negative | 502 | 418 |

### xgboost / priority2_integrated

Youths:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 215 | 51 |
| Negative | 91 | 117 |

Rows:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 978 | 228 |
| Negative | 430 | 490 |

### catboost / baseline

Youths:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 198 | 68 |
| Negative | 118 | 90 |

Rows:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 904 | 302 |
| Negative | 574 | 346 |

### catboost / priority2_integrated

Youths:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 219 | 47 |
| Negative | 92 | 116 |

Rows:

| Actual \ Predicted | Positive | Negative |
| --- | ---: | ---: |
| Positive | 1002 | 204 |
| Negative | 413 | 507 |

Source: gender-aware locally reconstructed Gold export; live SQL reconciliation pending.
Mendeley and interruption values are independent group summaries, not youth-level observations.
The code-1-female/code-2-male Mendeley mapping awaits source-codebook verification.
