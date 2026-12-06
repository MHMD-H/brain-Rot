# Final mart prediction (Phase 10)

This analysis predicts the FL579 youth respondent's five-category Q7 *perceived* impact of social media on mental well-being. It asks whether adding matched parent, UKHLS, Mendeley, and interruption summaries improves macro F1 over youth-only features **within each algorithm**. It makes no causal or clinical claim. The Gold ordinal export maps some source answers to NULL, so missing, don't-know, and inapplicable responses cannot be counted separately without a richer export.

## Files

- `config.py`: fixed schema, features, seed, split, CV folds, and optional raw-CSV resolution.
- `data.py`: CSV audit, complete-match cohort, full 16–18 cohort aggregation (`aggregate_all_youth`), raw `ZA9166_youths_v1-0-0.csv` loading/joining on `uniqid`, and one-row-per-youth validation.
- `raw_features.py`: leakage-free individual survey feature engineering (`q1..q13`, `dx1`, `sd3`, durations, risk indices, and polarity-aligned Likert composites) excluding IDs, `q7`, and survey weights.
- `preprocessing.py`: training-only numeric distribution audit, learned imputation, one-hot encoding, scaling, and fold-internal `TargetEncoder`.
- `ordinal.py`: `OrdinalLogistic`, Frank & Hall `OrdinalDecompositionClassifier`, and `SoftVotingEnsemble` (`HGB + OrdinalHGB + LogisticRegression + MLP`).
- `training.py`: youth-disjoint splits, Phase 10 matched baseline comparison (`catboost` optional with native `HistGradientBoostingClassifier` fallback), plus multi-cohort enriched comparisons across 5-class, within-1 tolerance, 3-class sentiment, binary negative-risk screening, and binary polarity tasks.
- `evaluation.py`: held-out class metrics, balanced accuracy, ordered MAE, `within_1_accuracy`, ROC-AUC, and paired bootstrap intervals.
- `tests/test_data.py`: `unittest`/`pytest`-compatible verification of aggregation, raw feature leakage guards, ordinal decomposition, soft ensemble, and training-only imputation.

## Input and exact commands

Run with an export of `main-db.gold.v_five_source_final_mart`. The CSV must have the 30 columns listed in `config.py`, in that order. A header row is accepted; the existing headerless export is also accepted. The export should be identified by its SHA-256 in `output/report.json`. Live Gold reconciliation requires a separate read-only database check; these scripts do not connect to SQL Server.

```powershell
python -m pip install pandas numpy scipy scikit-learn joblib
python backend/src/model/final_mart_prediction/tests/test_data.py
python backend/src/model/final_mart_prediction/training.py --input "C:\path\to\final-mart.csv" --raw-youth "C:\path\to\ZA9166_youths_v1-0-0.csv"
```

(`catboost` is optional; when absent, `training.py` automatically falls back to `HistGradientBoostingClassifier`. Pass `--no-raw` to run strictly on `final-mart.csv` without individual ZA9166 enrichment.)

If PowerShell is already in `backend/src/model/final_mart_prediction`, run each file directly:

```powershell
python config.py
python data.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv'
python preprocessing.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv'
python ordinal.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv'
python training.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv'
python evaluation.py --input 'C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv'
python tests/test_data.py
```

Each command has its own purpose. `data.py` writes `output/data_audit.json`; `preprocessing.py` writes `output/preprocessing_audit.json`; `ordinal.py` writes under `output/ordinal_only/`; `training.py` writes the four full-run models and reports under `output/`; `evaluation.py` requires those saved full-run models and writes `output/evaluation_check.json`. All outputs stay in the ignored local folder regardless of the terminal's current directory.

For another export, replace `--input` with its absolute path. `--output` can point to another **local, ignored** directory. The default `output/` is ignored by this folder's `.gitignore`; it holds split IDs, fitted pipelines, and aggregate reports. Never add respondent-level exports, split IDs, or `.joblib` files to Git. Only load the saved joblib files from a trusted local run.

## Cohort and features

All four match flags must equal 1. The source can repeat a youth across CRT tiers and interruption tasks. Stable youth fields and Q7 must agree across *all* source rows. Other stable matched fields must agree within the selected cohort. Cognitive scores are the equal mean of distinct CRT-tier group summaries; interruption scores are the equal mean of distinct CRT-tier × task group summaries. No arbitrary first scenario survives. The aggregation report counts repeated youths and gives age coverage. Q7 codes 1–5 are eligible in their documented order: very positive, rather positive, neutral, rather negative, very negative. Missing, code 6 (don't know), and other/inapplicable codes are separately excluded.

Baseline: FL579 school-day social-media hours, country, and gender group. Integrated: those same fields plus matched parent **total** screen-hour estimate, UKHLS loneliness and GHQ group means, Mendeley CRT and Reading Span tier means, and interruption post-response-time and accuracy-change scenario means. These source-group averages are **not measurements of the FL579 youth**. The course assumption treats each deduplicated youth and matched independent source-group summaries as an integrated analytical record; no verified common person ID joins the datasets. Match rules use baseline youth attributes, so source summaries can encode those attributes; a performance gain does not establish an independent source effect. Age is omitted when constant, as in the observed age-18 matched cohort. IDs, source counts, match flags, target/derivatives, the parent outcome-like perceived-impact mean, youth hours band, and CRT/task category labels are excluded.

The training partition alone determines mean versus median imputation by audited skew and IQR outliers. Imputers, one-hot encoding of nominal categories (with an explicit `Unknown` category for missing values), and ordinal-model scaling are fitted inside each CV training fold. CatBoost uses the same preprocessing except numeric scaling. The fixed seed is 42; the split is 80/20, stratified by Q7, with three stratified CV folds and macro F1 selection. The test set is evaluated once per frozen pipeline. The paired bootstrap interval describes uncertainty in the test-cohort difference; it does not correct the independent-group matching limitation. Per-class scores, class support, confusion matrices, selected settings, candidate grids, package versions, and the input fingerprint are in `report.json`.
