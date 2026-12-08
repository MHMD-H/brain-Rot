# Priority 1, five-class Q7 — local validation (8 December 2026)

**Input:** historical `final-mart.csv` joined by the unique FL579 youth `uniqid`
to the two source answers in `ZA9166_youths_v1-0-0.csv`. Original final export:
SHA-256 `a2e9777c254d4bc2c48973cdc7fcb0f0144615b41a305fd0161e8658265354d5`;
youth source: `e9a483c299f42076011a6832a4886459133f194f0498135418f68d4fe2c9c25a`;
reconstructed 32-column export:
`223f027a98e06956d2491c41cf0fd5f0b0069e8e8cd3691bfe3a4cc1448f2f6e`.
The reconstructed CSV, saved fitted pipelines, split IDs, and full audits are
in ignored `output_priority1_five_class/`. **SQL Server was unreachable; these
results do not verify that the modified Gold SQL produces the same export.**

The historical export had 30,543 scenario rows and 10,047 distinct youths.
Fully matched selection left 4,377 youths; 4,302 had valid original Q7 codes
1–5. Class counts: 472 very positive, 1,061 rather positive, 1,537 neutral,
961 rather negative, and 271 very negative. One stratified youth-disjoint
80/20 split yielded 3,441 training and 861 test youths for every experiment.
Hyperparameters were selected by training-only three-fold CV on macro F1.
Original Q7 category order was retained; no class grouping or synthetic rows.

| Model | Features | CV macro F1 | Test macro F1 | Test ordinal MAE | Test accuracy |
| --- | --- | ---: | ---: | ---: | ---: |
| Ordinal Logistic | baseline | 0.150 | 0.153 | 0.804 | 0.372 |
| Ordinal Logistic | + Q4.2 and Q6a | 0.214 | 0.209 | 0.792 | 0.375 |
| Ordinal Logistic | + independent source groups | 0.221 | 0.210 | 0.796 | 0.377 |
| OGBoost | baseline | 0.139 | 0.136 | 0.814 | 0.358 |
| OGBoost | + Q4.2 and Q6a | 0.169 | 0.182 | 0.800 | 0.380 |
| OGBoost | + independent source groups | 0.170 | 0.178 | 0.806 | 0.375 |
| CatBoost MultiClass | baseline | 0.186 | 0.205 | 0.804 | 0.395 |
| CatBoost MultiClass | + Q4.2 and Q6a | 0.220 | 0.255 | 0.804 | 0.398 |
| CatBoost MultiClass | + independent source groups | 0.218 | 0.237 | 0.819 | 0.389 |

On this fixed test cohort, priority 1 minus baseline macro F1 was +0.056
(paired bootstrap 95% interval [0.031, 0.081]) for Ordinal Logistic, +0.047
([0.024, 0.069]) for OGBoost, and +0.050 ([0.022, 0.079]) for CatBoost.
The subsequent integrated-group change was +0.001, −0.005, and −0.019,
respectively; all three bootstrap intervals crossed zero. These are descriptive
intervals from one held-out split, not independent replication.

Q4.2 and Q6a are contemporary self-reported perceptions/reasons and must not
be read as causes of Q7. Parent, UKHLS, Mendeley, and interruption features
are matched independent **group averages**, never observations of the FL579
youth. Their matching criteria can encode the baseline variables. A fresh
32-column Gold export and the exact same commands in `README.md` are required
before publishing the SQL-backed outcome.
