# Mendeley gender-aware join: local retraining (8 December 2026)

The final mart's Mendeley summary is now grouped and joined on youth age,
gender and the floored one-hour social-media use band. The Nature Silver
mapping is `Gender=1 -> female`, `Gender=2 -> male`; this mapping remains an
assumption pending the questionnaire's codebook. Independent Mendeley survey
participants are **not** the same people as the FL579 youths.

The archived 47-row Mendeley Gold export contains 9 `Code_1` and 38 `Code_2`
respondents, all aged 18. Before gender splitting, its 20 age/hour/CRT
groups reconciled against the original final-mart export: exact response
counts and mean CRT/RSPAN within 0.0001. A local reconstruction produced
23,553 scenario rows for the same 10,047 youths (previously 30,543 rows).
Distinct youth with Mendeley groups decreased from 4,932 to 4,032: 1,667
female, 2,365 male. Age-16 and age-17 youths cannot match this age-18 source.
The SQL view was not executed; these are reconstructed export results.

**Three-label Q7, gender-aware join:** The fully matched cohort now has
3,668 valid-Q7 youths; stratified youth-disjoint split: 2,934 training,
734 test. Hyperparameters were chosen by three-fold training-only CV.

| Model | Youth Q4/Q6a/Q6b/Q10 test macro F1 / accuracy | + independent source summaries test macro F1 / accuracy |
| --- | ---: | ---: |
| Ordinal Logistic | 0.468 / 47.1% | 0.473 / 47.7% |
| OGBoost | 0.498 / 50.5% | 0.489 / 49.6% |
| CatBoost | **0.519 / 52.3%** | 0.515 / 52.3% |

**Effect of changing only the Mendeley join on the same eligible youths and
the exact same train/test IDs:** The original pooled groups and gender-aware
groups were each retrained with the priority-2 integrated feature set.

| Model | Pooled test macro F1 / accuracy | Gender-aware test macro F1 / accuracy | F1 change, paired bootstrap 95% interval |
| --- | ---: | ---: | ---: |
| Ordinal Logistic | 0.478 / 48.2% | 0.473 / 47.7% | -0.005 [-0.013, 0.002] |
| OGBoost | 0.493 / 50.0% | 0.489 / 49.6% | -0.003 [-0.016, 0.009] |
| CatBoost | 0.509 / 51.6% | 0.515 / 52.3% | +0.006 [-0.008, 0.020] |

All three paired intervals include zero. None establishes a reliable gain
from the gender-aware group join. All fitted Ordinal Logistic variants in
the gender-aware run and the old same-cohort comparator converged. The
best youth-only CatBoost result also means the independent summaries have
not improved the best observed held-out macro F1 in this run.

The 52.3% accuracy above cannot be compared directly with the previous
50.5% on 861 test youths: the cohort and test IDs changed when gender
filtering reduced Mendeley coverage. The paired 734-youth comparison is the
appropriate comparison for the join change.

Local artifacts and full metrics: ignored `output_priority2_gender_matched/`
(`local_gender_mart.provenance.local.json`, `after_join/run_audit.local.json`,
`before_join/run_audit.local.json`, `paired_comparison.local.json`, model files
and identical split ID lists). This is local export reconstruction; reconcile
the live Gold view and check the source gender mapping before deployment.
