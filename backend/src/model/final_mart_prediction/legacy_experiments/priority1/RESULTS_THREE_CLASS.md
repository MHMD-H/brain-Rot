# Q7 grouped into three labels — local validation (8 December 2026)

The only target change is `1,2 -> Positive (1)`, `3 -> Neutral (2)`, and
`4,5 -> Negative (3)`. The raw five-category Q7 source codes remain in the
32-column final mart and input audit. The earlier five-class experiments and
models remain saved separately. This run reuses their exact 3,441/861
youth-disjoint train/test IDs (matching split SHA-256
`a884d1d6d8c84b5c449f7f3e9bfd376812a22cfbd43cbfed2ae4fea34a94754d`).
The 4,302 eligible youths comprise 1,533 Positive, 1,537 Neutral, and
1,232 Negative; test support is 307, 308, and 246, respectively.

| Model | Feature set | CV macro F1 | Test macro F1 | Test ordinal MAE | Test accuracy |
| --- | --- | ---: | ---: | ---: | ---: |
| Ordinal Logistic | Baseline | 0.399 | 0.413 | 0.715 | 0.427 |
| Ordinal Logistic | + Q4.2 and Q6a | 0.444 | 0.458 | 0.654 | 0.462 |
| Ordinal Logistic | + independent source groups | 0.440 | 0.457 | 0.656 | 0.461 |
| OGBoost | Baseline | 0.394 | 0.415 | 0.697 | 0.439 |
| OGBoost | + Q4.2 and Q6a | 0.439 | 0.470 | 0.648 | 0.477 |
| OGBoost | + independent source groups | 0.437 | 0.459 | 0.656 | 0.468 |
| CatBoost MultiClass | Baseline | 0.392 | 0.381 | 0.727 | 0.417 |
| CatBoost MultiClass | + Q4.2 and Q6a | 0.462 | **0.476** | 0.677 | 0.477 |
| CatBoost MultiClass | + independent source groups | 0.462 | 0.474 | 0.672 | 0.477 |

Priority 1 minus baseline test macro F1: +0.044 for Ordinal Logistic,
+0.055 for OGBoost, +0.095 for CatBoost. Paired bootstrap 95% intervals
were [0.007, 0.084], [0.018, 0.094], and [0.054, 0.135]. Adding the
independent source-group summaries after Q4.2/Q6a changed test macro F1
by −0.001, −0.011, and −0.002; the three intervals included zero.
These are descriptive results from one held-out split.

**Input limitation:** Same historical 30-column Gold export plus exactly
two answers matched by unique youth source ID from the ZA9166 youth CSV;
reconstructed export SHA-256
`223f027a98e06956d2491c41cf0fd5f0b0069e8e8cd3691bfe3a4cc1448f2f6e`.
SQL Server was unreachable, so the updated Gold SQL has not been executed
or reconciled to this export. All saved models, test confusion matrices,
per-class scores, CV parameters, and split IDs are in the local ignored
`output_priority1_three_class/{ordinal_final,ogboost_final,catboost_final}`
folders. The three-class task has fewer outcomes than the five-class task:
their raw accuracy and macro F1 numbers should not be interpreted as a
like-for-like improvement of the same classification task.

The added group summaries originate from independent participants and are
not individual measurements of the FL579 youths. None of these associations
establishes a causal effect.
