# Final mart preprocessing

`FinalMartPreprocessor(path)` reads the final-mart CSV into a pandas DataFrame. `prepare(numeric_columns, categorical_columns)` keeps one row per youth, fills missing numeric values with the median, normalizes numeric values to 0–1, fills missing categories with `Unknown`, and uses scikit-learn `OneHotEncoder` for categorical columns. It produces **one feature table**, with no train/test split or model training.

The default features are age, youth social-media hours, gender, and country. Q7 and youth IDs are saved separately as context; they are not model features. Parent, UKHLS, Mendeley, and experiment group summaries are excluded because a missing group match is not a missing individual measurement.

```powershell
python -m pip install -r backend/src/preprocessing/requirements.txt
python backend/src/preprocessing/final_mart_preprocessor.py
```

The default input is `C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv`; pass `--path` to use another CSV. Local results are written to the ignored `backend/src/preprocessing/output/` directory: `features.csv`, `context.csv`, `preprocessing_pipeline.joblib`, and `preprocessing_report.json`. Keep these individual-level files local.

This fitted pipeline is for exploration on the full deduplicated youth cohort. If you later evaluate a model on a held-out test set, split respondents first and fit a new preprocessing pipeline on the training set only. The current CSV still needs comparison with SQL Server for completeness. Review the one-hot country columns before K-Means because they can dominate distance calculations.

The separate [matched final-mart clustering run](../model/youth_clustering/README.md) does **not** train on this exploratory `features.csv`. It fits a fresh, source-balanced pipeline on matched rows, using training respondents only for preprocessing and K selection.
