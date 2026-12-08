# Q7 binary sensitivity: positive versus negative

Original FL579 Q7 codes `1/2` form **positive**; `4/5` form **negative**.
Code `3` (neutral) is **excluded**, not merged with either side. The
gender-aware locally reconstructed final mart's fully matched cohort has
1,301 neutral youths and 56 missing/other targets excluded, leaving 2,367
eligible youths with 10,526 linked scenario rows. The youth-disjoint,
original-four-code-stratified split has 1,893 train and 474 test youths
(8,400 / 2,126 scenario rows). The same youth IDs and three youth-disjoint
CV folds are used for one-row and all-scenario training. Scenario probabilities
are averaged per youth before primary evaluation. Repeated rows are not
additional respondents and are unweighted during fitting.
All eligible youths are 18 years old because the matched Mendeley cohort has
only age-18 respondents. The test supports are 266 positive and 208 negative.

The four cumulative feature sets are: `baseline` (youth social-media hours,
country, gender); `priority1` adds Q4_2 perceived social-media time and Q6a
primary reason; `priority2` adds ten Q6b additional-reason and thirteen Q10
seen/experienced selection indicators; `priority2_integrated` adds seven
numeric summaries from independent parent, UKHLS, Mendeley and interruption
cohorts. Their counts, join flags, CRT tier and task code are not predictors.
The experiment now includes all 24 combinations of three models, four feature
sets, and two row policies on the same youth split.

| Model | Features | One-row macro F1 / accuracy | Repeated-row macro F1 / accuracy |
| --- | --- | ---: | ---: |
| Ordinal Logistic | Baseline | 0.585 / 61.0% | 0.602 / 61.6% |
| Ordinal Logistic | + Q4_2, Q6a | 0.634 / 64.3% | 0.640 / 65.0% |
| Ordinal Logistic | Youth Q4/Q6a/Q6b/Q10 | 0.699 / 71.1% | 0.694 / 70.5% |
| Ordinal Logistic | + independent source summaries | 0.699 / 71.1% | **0.702 / 71.3%** |
| OGBoost | Baseline | 0.567 / 59.7% | 0.593 / 61.4% |
| OGBoost | + Q4_2, Q6a | 0.650 / 66.7% | 0.645 / 65.6% |
| OGBoost | Youth Q4/Q6a/Q6b/Q10 | 0.687 / 70.3% | 0.678 / 69.4% |
| OGBoost | + independent source summaries | 0.690 / 70.5% | 0.686 / 70.0% |
| CatBoost | Baseline | 0.587 / 61.2% | 0.586 / 60.8% |
| CatBoost | + Q4_2, Q6a | 0.632 / 64.6% | 0.645 / 65.8% |
| CatBoost | Youth Q4/Q6a/Q6b/Q10 | 0.699 / **71.3%** | 0.690 / 70.3% |
| CatBoost | + independent source summaries | 0.691 / 70.7% | 0.692 / 70.7% |

The best macro-F1 model identifies 80.8% of positives and 59.1% of negatives. For that same
feature set, the paired bootstrap 95% interval for repeated minus one-row
macro F1 is [-0.013, 0.020]; all six policy comparisons have intervals
including zero. Thus keeping scenario duplicates did not establish a reliable
gain. All eight fitted Ordinal Logistic variants converged.

The binary task is easier and excludes 1,301 neutral youths, so its ~71%
accuracy is **not** a like-for-like improvement over ~52% in the three-label
task. Its majority-class test accuracy is 266/474 = 56.1%.

These results come from the gender-aware **local reconstruction** of an
earlier Gold export; SQL Server was unavailable for live verification. The
Mendeley gender code mapping also remains an assumption pending the source
codebook. Full parameters, CV scores, per-class metrics, confusion matrices,
models and identical split lists are saved under ignored
`output_priority2_binary/`.
