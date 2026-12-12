# V2 analysis and training protocol

Input: the complete 62-column `final-mart-V2.csv`, read without source mutation.
Validation checks the schema, ranges, original respondent IDs, target consistency,
scenario grain, match flags, all seven additions, and signed weekend difference.
The raw export has 23,553 scenarios / 10,047 youths. These are local-export checks,
not live SQL reconciliation. No derived smartphone feature is present.

## Module responsibilities

| Module | Responsibility |
|---|---|
| `schema.py` | V2 names and explicit source order; preserve original source prefix |
| `validation.py` | Source quality and invariants |
| `cohort.py` | Linkage categories and binary target |
| `feature_sets.py` | Predeclared feature ablations |
| `aggregation.py` | Stable youth fields and distinct-unit external means |
| `selection.py` | One intact scenario per youth, fixed seed, no averaging |
| `splitting.py` | Shared original-respondent split and CV assignments |
| `transformers.py` | Existing imputation, one-hot, scaling and spline builders |
| `pipeline.py` | V2 fold-local transformation policy |
| `exports.py` | Private prepared cohort CSVs with shared split/CV assignments |

Shared transformers retain the recorded median/encoding/scaling/spline policy.
The numeric-policy tests and saved-artifact verification protect the current
behavior. Estimators and frozen parameter grids live in `training/estimators.py`;
no historical trainer is imported by the active workflow.

## Three all-youth experiments

| Experiment | Population | Grain |
|---|---|---|
| `all_scenarios` | All eligible youths, full or partial linkage | Youth × scenario |
| `all_youth` | All eligible youths | One aggregated row per youth |
| `all_youth_single_scenario` | All eligible youths | One intact source scenario per youth, without means |

Incomplete linkage is not equivalent to no linkage. EDA shows incomplete cases
separately, but the all-population training experiments contain both groups.
Binary Q7 positive is 1/2, negative is 4/5; neutral and missing are excluded only
from supervised training, retained in EDA. Q7 measures perceived impact.

Stable youth fields, target, parent/UKHLS summaries, and linkage must agree within
each youth. They retain one value, never an indiscriminate mean of category codes.
CRT/RSpan means count each distinct CRT group once. Interruption means count each
distinct CRT group/task combination once. Source response counts, scenario IDs,
thresholds, and task/category identifiers are not predictive inputs. External
means are unweighted across distinct analytical groups, not reconstructed
participant-weighted statistics. Missing groups remain missing.

The single-scenario variant ranks available scenarios using SHA256 of
`[42, original respondent ID, CRT group, task]`, then retains the lowest hash.
This fixed-seed representative draw is invariant to CSV row order and regenerated
surrogate IDs. It never consults Q7, feature values or model performance. Every
selected record is an intact original row, not a combination of column values.
It represents one available scenario, not an average of all available scenarios.
Do not tune the selection seed using test performance.

## Shared splits and preprocessing

Split original respondent IDs, seed 42, 80/20 stratified by binary Q7 within each
full/incomplete-linkage population. Match-complete membership reproduces the
historical V1 split. Extend it with an independently split incomplete population.
Every youth keeps the same outer split and one of three training CV folds in all
three experiments. No youth appears in training and test or opposite CV sides.
Fold assignment is stratified within linkage group. No test labels select models.

Numeric median imputation, nominal one-hot with `Unknown`, survey answer one-hot
with missing code -1, and ignore-unknown encoding follow the existing policy.
Only the ordinal model scales numeric fields and applies the original 4-knot,
degree-3 spline to social-media hours. All transforms are fit inside each training
fold. A wholly missing training numeric feature is retained as zero through
`SimpleImputer(keep_empty_features=True)`; this is audited, not estimated from test.
Values near 24 hours and IQR outliers are reported, not deleted. No SMOTE,
automatic outlier removal, target encoding, extra scaling, or class weights added.

The seven additions are ordinary numeric predictors with the same median policy.
Age remains excluded, as before; this keeps feature-change experiments focused,
but should be considered in interpreting comparisons with the all-age population.

## Ablations and evaluation

| Feature set | Count | Content |
|---|---:|---|
| `baseline` | 3 | Social-media hours, country, gender |
| `youth_expanded` | 35 | Youth original + seven activity/screen additions |
| `integrated` | 42 | Youth expanded + seven independent-source means |

The three algorithms and their original grids are reused: binary Ordinal
Logistic, XGBoost, CatBoost. The ordinal two-class special case is a binary model,
not the original five-category task. Select parameters by mean youth-level CV
accuracy, Macro-F1 tie-break. Scenario training retains original row weighting;
aggregate scenario probabilities for one-vote-per-youth CV and test evaluation.
Single-youth experiments have one training row and probability vector per person.
The executed configuration uses CPU CatBoost (`--catboost-cpu`) following a slow
GPU search, while XGBoost continues to request CUDA. Ordinal remains on CPU.

Save accuracy, Macro-F1, per-class precision/recall/F1, class support, confusion
matrix, ROC-AUC (negative as positive event), average precision for negative,
log loss, and Brier score. Balanced accuracy is not presented. Predictions and
IDs are ignored local outputs. All three representations share the same youths
and test membership; compare feature changes and representations on those youths.

Source-group matching is an analytical assumption, not verified person linkage.
Fully matched youths are age 18; all-youth experiments include ages 16–18.
This split reuses historically inspected participants, so it is not new external
validation. EDA is descriptive and unweighted. No accuracy increase is promised.
