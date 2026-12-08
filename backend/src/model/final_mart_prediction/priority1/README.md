# Priority 1 youth features: five-class Q7

This experiment keeps all five ordered FL579 youth Q7 responses (1 very positive
through 5 very negative). The baseline uses school-day social-media hours,
country, and youth gender. `priority1` additionally uses Q4.2 perceived amount
of time on social media and Q6a primary reason for using social media.
`priority1_integrated` adds the seven existing parent/UKHLS/Mendeley/experiment
group summaries. Compare feature sets *within each algorithm* on the same
distinct youths and the same 80/20 stratified split; select tuning parameters
with training-only three-fold CV. `Q4_2` codes 1-3 and `Q6a` codes 1-9 are
nominal categories, one-hot encoded with a distinct missing category;
don't-know, inapplicable and blank are not fabricated into a particular reason.
Numeric missing values use a
training-fold median. The ordinal logistic model fits cubic splines for hours
inside the pipeline; OGBoost and CatBoost fit nonlinear relationships directly.

The two SQL columns are inserted immediately after `youth_perceived_impact_ordinal`
in `gold.v_five_source_final_mart`. Rerun the FL579 Gold views script before the
final mart script, then export **all 32 columns in view order**. Export a header
row if possible; the loader validates the exact header and source-code domains.

```powershell
python -m pip install ogboost==0.8.4
python backend/src/model/final_mart_prediction/priority1/train.py --input 'PATH_TO_NEW_FINAL_MART.csv'
python backend/src/model/final_mart_prediction/priority1/train.py --input 'PATH_TO_NEW_FINAL_MART.csv' --labels three
python -m pytest backend/src/model/final_mart_prediction/priority1/test_priority1.py -q
```

If package-index access is unavailable, download wheels on a connected
Windows/Python 3.12 machine with
`python -m pip download "ogboost==0.8.4" --only-binary=:all: --dest ogboost-wheels`,
then install them with
`python -m pip install --no-index --find-links ogboost-wheels ogboost==0.8.4`.
The current run used a local, ignored `vendor/` folder instead of modifying
the global Python environment. To use that local installation in PowerShell,
set `$env:PYTHONPATH=(Resolve-Path 'backend/src/model/final_mart_prediction/output_priority1_five_class/vendor').Path`
before invoking `train.py`.

Until SQL Server is available, `prepare_local_export.py` can reconstruct only
the two new answers from the historical 30-column final-mart CSV and the
matching ZA9166 youth source file. It checks unique source IDs, all final youth
IDs, answer categories, and repeated scenario consistency, and writes an
ignored local 32-column CSV plus the two input checksums. This validates model
code but **does not validate the updated SQL mart**. A new SQL export is needed
for final reported results.

```powershell
python backend/src/model/final_mart_prediction/priority1/prepare_local_export.py --old-final 'PATH_TO_OLD_FINAL.csv' --youth-source 'PATH_TO_ZA9166_youths.csv'
```

All artifacts are under ignored `output_priority1_five_class/`: model pipelines,
full local audit, split IDs, and aggregate `report.md`. Do not commit individual
responses or model artifacts. `OGBoost` requires labels 0-4 internally; reported
predictions are restored to the original 1-5 source codes. `CatBoost MultiClass`
is a nominal competitor, while the other two models honor ordinal ordering.

The optional `--labels three` run maps original Q7 codes `1,2 -> positive (1)`,
`3 -> neutral (2)`, and `4,5 -> negative (3)`. It retains all five source codes
in the audit and makes the train/test split stratified on those original codes,
so it uses the same youths as the five-class run. Its artifacts are saved
separately under ignored `output_priority1_three_class/`; original five-class
models and reports are not overwritten. OGBoost receives labels `0,1,2`
internally and reported predictions are shifted back to `1,2,3`.
Source-group summaries come from independent respondents, not measurements of
the FL579 youth; predictive improvement is not a causal or cross-person effect.
