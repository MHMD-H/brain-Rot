# Final mart V2 - three all-youth experiments

Input SHA-256: `11119fe2cec397816980c7084f0a8e4102a9c43f01e60bfe0b77dbf11f205e87`

Binary Q7: positive=original 1/2; negative=4/5. Neutral/missing excluded.
Independent source-group summaries are not measurements of the same youth.
All experiments contain both fully and incompletely linked youths and share identical respondent-level outer/CV assignments.
Linkage-stratified seed-42 assignments are retained unchanged for comparability; linkage is not a separate training experiment.
all_scenarios retains repeated rows; all_youth averages distinct external units; all_youth_single_scenario selects one intact source row per youth without means.
Single-scenario selection: minimum SHA256 of [seed=42, original youth ID, CRT group, task], independent of target, surrogate IDs, row order and model scores.
Preprocessing uses training-fold median and one-hot; ordinal additionally uses scaling and the original hours spline.
An all-null training numeric feature is retained as zero by keep_empty_features; never filled using test values.
Scenario training retains its existing row weighting; evaluation averages scenario probabilities per youth.
Feature sets: baseline=3, youth_expanded=35, integrated=42.
Age remains excluded to isolate the requested feature changes. Source-group summaries are contextual rather than personal measurements.
Candidate selection: three-fold youth-level accuracy, Macro-F1 tie-break. Test is not used for tuning.
These are re-used historical test participants, not a new untouched external validation cohort.

GPU requested: True; CatBoost CPU override: True.

| Population / grain | Train rows | Train youth | Test rows | Test youth |
|---|---:|---:|---:|---:|
| all_scenarios | 12134 | 5262 | 3027 | 1317 |
| all_youth | 5262 | 5262 | 1317 | 1317 |
| all_youth_single_scenario | 5262 | 5262 | 1317 | 1317 |

## Majority-class reference

Predict the majority class observed in training for every test youth.

- all_scenarios: majority=positive; test accuracy 65.60%.
- all_youth: majority=positive; test accuracy 65.60%.
- all_youth_single_scenario: majority=positive; test accuracy 65.60%.

ROC-AUC uses a 0-1 scale and negative perceived impact as the event. It is not the proportion correctly classified. Selection remains CV accuracy.

| Experiment | Model | Features | CV accuracy | Test accuracy | ROC-AUC | Macro-F1 | Negative recall |
|---|---|---|---:|---:|---:|---:|---:|
| all_scenarios | ordinal_logistic | baseline | 68.99% | 69.02% | 0.696 | 61.85% | 37.31% |
| all_scenarios | ordinal_logistic | youth_expanded | 77.39% | 75.78% | 0.781 | 71.30% | 52.76% |
| all_scenarios | ordinal_logistic | integrated | 77.23% | 75.40% | 0.783 | 70.71% | 51.43% |
| all_scenarios | catboost | baseline | 69.61% | 69.70% | 0.704 | 63.25% | 40.40% |
| all_scenarios | catboost | youth_expanded | 77.88% | 76.46% | 0.809 | 71.73% | 51.66% |
| all_scenarios | catboost | integrated | 77.52% | 76.23% | 0.804 | 71.72% | 52.76% |
| all_scenarios | xgboost | baseline | 69.61% | 69.17% | 0.702 | 62.16% | 37.97% |
| all_scenarios | xgboost | youth_expanded | 77.33% | 76.46% | 0.807 | 72.01% | 53.20% |
| all_scenarios | xgboost | integrated | 77.69% | 76.01% | 0.806 | 70.96% | 49.89% |
| all_youth | ordinal_logistic | baseline | 68.68% | 68.72% | 0.702 | 60.76% | 34.44% |
| all_youth | ordinal_logistic | youth_expanded | 77.54% | 76.16% | 0.789 | 71.14% | 50.11% |
| all_youth | ordinal_logistic | integrated | 77.59% | 75.40% | 0.789 | 70.67% | 51.21% |
| all_youth | catboost | baseline | 69.57% | 69.55% | 0.713 | 61.10% | 33.33% |
| all_youth | catboost | youth_expanded | 77.84% | 76.84% | 0.812 | 72.08% | 51.66% |
| all_youth | catboost | integrated | 77.78% | 76.92% | 0.812 | 72.52% | 53.64% |
| all_youth | xgboost | baseline | 69.65% | 69.02% | 0.711 | 60.87% | 34.00% |
| all_youth | xgboost | youth_expanded | 77.54% | 76.84% | 0.810 | 71.86% | 50.55% |
| all_youth | xgboost | integrated | 77.58% | 76.31% | 0.810 | 71.37% | 50.55% |
| all_youth_single_scenario | ordinal_logistic | baseline | 68.68% | 68.72% | 0.702 | 60.76% | 34.44% |
| all_youth_single_scenario | ordinal_logistic | youth_expanded | 77.54% | 76.16% | 0.789 | 71.14% | 50.11% |
| all_youth_single_scenario | ordinal_logistic | integrated | 77.65% | 76.16% | 0.790 | 71.40% | 51.43% |
| all_youth_single_scenario | catboost | baseline | 69.57% | 69.55% | 0.713 | 61.10% | 33.33% |
| all_youth_single_scenario | catboost | youth_expanded | 77.84% | 76.84% | 0.812 | 72.08% | 51.66% |
| all_youth_single_scenario | catboost | integrated | 77.88% | 76.39% | 0.814 | 71.78% | 52.32% |
| all_youth_single_scenario | xgboost | baseline | 69.65% | 69.02% | 0.711 | 60.87% | 34.00% |
| all_youth_single_scenario | xgboost | youth_expanded | 77.54% | 76.84% | 0.810 | 71.86% | 50.55% |
| all_youth_single_scenario | xgboost | integrated | 77.54% | 76.16% | 0.809 | 71.49% | 51.88% |

## Selection and interpretation

All three representations use the same train/test youths. Compare feature changes within a representation and representation changes on these shared youths.
For each population/grain, choose a candidate by CV only; the highest test score is descriptive, not a tuning rule.
- all_scenarios: CV-selected catboost / youth_expanded; test accuracy 76.46%; ROC-AUC 0.809.
- all_youth: CV-selected catboost / youth_expanded; test accuracy 76.84%; ROC-AUC 0.812.
- all_youth_single_scenario: CV-selected catboost / integrated; test accuracy 76.39%; ROC-AUC 0.814.


## Delivery evidence

See [the evaluation guide](../backend/src/model/final_mart_prediction/testing_evaluation/README.md) for the executed notebooks, PNG figures, catalogs, CSV metrics and paired comparisons. All current pipelines and source fingerprints are verified.
