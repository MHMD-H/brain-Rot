# Final mart prediction (Phase 10)

This analysis predicts the FL579 youth respondent's three grouped Q7 *perceived* impact classes: positive (original codes 1–2), neutral (3), and negative (4–5). It asks whether adding matched parent, UKHLS, Mendeley, and interruption summaries improves macro F1 over youth-only features **within each algorithm**. It makes no causal or clinical claim. The Gold ordinal export maps some source answers to NULL, so missing, don't-know, and inapplicable responses cannot be counted separately without a richer export.

## Files

- `config.py`: fixed schema, features, seed, split, and CV folds.
- `data.py`: CSV audit, complete-match cohort, stable-field checks, and one-row-per-youth aggregation.
- `preprocessing.py`: training-only numeric distribution audit and learned imputation, encoding, and scaling.
- `ordinal.py`: scikit-learn-compatible proportional-odds logistic model for three grouped classes, optimized with SciPy.
- `training.py`: one stratified youth split, four training-only grid searches, local artifacts, and reports.
- `evaluation.py`: held-out class metrics, ordered MAE, and paired bootstrap interval for integrated minus baseline macro F1.
- `report.md` and `report.json` display only test accuracy and positive-class recall for the model selected by training cross-validation. Accuracy is correct test predictions divided by evaluated youths; positive recall is correctly identified positive youths divided by all actual positive youths. The complete run audit remains in ignored `run_audit.local.json` for reproducibility.
- Every `.py` file is directly runnable from this folder. `config.py` prints settings; `data.py` audits the source/cohort; `preprocessing.py` audits the training partition; `ordinal.py` trains the two ordinal experiments; `training.py` trains all four experiments; `evaluation.py` rechecks saved models; `tests/test_data.py` runs the tests.
- `tests/test_data.py`: aggregation conflict and weighting checks, youth-disjoint split and training-only imputation check.

## Input and exact commands

Run with an export of `main-db.gold.v_five_source_final_mart`. The CSV must have the 30 columns listed in `config.py`, in that order. A header row is accepted; the existing headerless export is also accepted. The export is identified by its SHA-256 in the ignored `run_audit.local.json`. Live Gold reconciliation requires a separate read-only database check; these scripts do not connect to SQL Server.

```powershell
python -m pip install pandas numpy scipy scikit-learn catboost joblib pytest
python backend/src/model/final_mart_prediction/tests/test_data.py
python backend/src/model/final_mart_prediction/training.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv' --output backend/src/model/final_mart_prediction/output_three_class
python backend/src/model/final_mart_prediction/training.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv' --output backend/src/model/final_mart_prediction/output_three_class/weighted_mild --algorithm catboost --negative-weights 1.1,1.25
python backend/src/model/final_mart_prediction/training.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv' --cohort all_youth
python backend/src/model/final_mart_prediction/training.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv' --cohort all_youth --algorithm catboost --negative-weights 1.1,1.25 --output backend/src/model/final_mart_prediction/output_three_class_all_youth/weighted_mild
python backend/src/model/final_mart_prediction/training.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv' --cohort all_youth --algorithm catboost --neutral-weights 1,1.25,1.5,2 --negative-weights 1,1.25,1.5,2 --output backend/src/model/final_mart_prediction/output_three_class_all_youth/weighted_both
python backend/src/model/final_mart_prediction/training.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv' --cohort all_youth --selection-metric accuracy --output backend/src/model/final_mart_prediction/output_three_class_all_youth/accuracy_search
python backend/src/model/final_mart_prediction/training.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv' --cohort all_youth --selection-metric accuracy --algorithm random_forest --output backend/src/model/final_mart_prediction/output_three_class_all_youth/accuracy_forest
```

If PowerShell is already in `backend/src/model/final_mart_prediction`, run each file directly:

```powershell
python config.py
python data.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv'
python preprocessing.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv'
python ordinal.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv'
python training.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv' --output output_three_class
python evaluation.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv' --output output_three_class
python tests/test_data.py
```

Each command has its own purpose. `data.py` writes `output/data_audit.json`; `preprocessing.py` writes `output_three_class/preprocessing_audit.json`; `ordinal.py` writes under `output_three_class/ordinal_only/`; `training.py` writes the four three-class models and reports under `output_three_class/`; `evaluation.py` requires those saved models and writes `output_three_class/evaluation_check.json`. Results and model files stay in ignored local folders regardless of the terminal's current directory.


For another export, replace `--input` with its absolute path. `--output` can point to another **local, ignored** directory. `output_three_class/` is ignored by this folder's `.gitignore`; it holds split IDs, fitted pipelines, and aggregate reports. The previous five-class results remain in `output/`. Never add respondent-level exports, split IDs, or `.joblib` files to Git. Only load the saved joblib files from a trusted local run.

The `--cohort all_youth` run writes to the ignored `output_three_class_all_youth/` folder by default. The export contains 30,543 rows but 10,047 distinct youths; 9,509 have valid Q7 answers. Repeated scenario rows must be collapsed to one row per youth before splitting. Missing independent-source summaries are imputed from training data.


## Cohort and features

By default, all four match flags must equal 1. With `--cohort all_youth`, every youth in the export is eligible and unavailable source summaries remain missing until the training pipeline imputes them. The source can repeat a youth across CRT tiers and interruption tasks. Stable youth fields and Q7 must agree across *all* source rows. Other stable matched fields must agree within the selected cohort. Cognitive scores are the equal mean of distinct CRT-tier group summaries; interruption scores are the equal mean of distinct CRT-tier × task group summaries. No arbitrary first scenario survives. The aggregation report counts repeated youths and gives age coverage. Original Q7 codes 1–5 are eligible in their documented order: very positive, rather positive, neutral, rather negative, very negative. The model groups 1–2 as positive, 3 as neutral, and 4–5 as negative; the original support remains in the audit. Missing, code 6 (don't know), and other/inapplicable codes are separately excluded.

Baseline: FL579 school-day social-media hours, country, and gender group. Integrated: those same fields plus matched parent **total** screen-hour estimate, UKHLS loneliness and GHQ group means, Mendeley CRT and Reading Span tier means, and interruption post-response-time and accuracy-change scenario means. These source-group averages are **not measurements of the FL579 youth**. The course assumption treats each deduplicated youth and matched independent source-group summaries as an integrated analytical record; no verified common person ID joins the datasets. Match rules use baseline youth attributes, so source summaries can encode those attributes; a performance gain does not establish an independent source effect. Age is omitted when constant, as in the observed age-18 matched cohort. IDs, source counts, match flags, target/derivatives, the parent outcome-like perceived-impact mean, youth hours band, and CRT/task category labels are excluded.

The training partition alone determines mean versus median imputation by audited skew and IQR outliers. Imputers, one-hot encoding of nominal categories (with an explicit `Unknown` category for missing values), and ordinal-model scaling are fitted inside each CV training fold. CatBoost uses the same preprocessing except numeric scaling. The fixed seed is 42; the split is 80/20, stratified by Q7, with three stratified CV folds and macro F1 selection. The test set is evaluated once per frozen pipeline. The paired bootstrap interval describes uncertainty in the test-cohort difference; it does not correct the independent-group matching limitation. Per-class scores, class support, confusion matrices, selected settings, candidate grids, package versions, and the input fingerprint are retained in ignored `run_audit.local.json`.
