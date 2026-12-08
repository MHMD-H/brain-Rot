# Final V1 binary Q7 modeling

The one current report is [docs/FINAL_ANALYSIS.md](../../../../docs/FINAL_ANALYSIS.md). It is generated from local audits and records preprocessing, six evaluations, confusion matrices, and three K-Means profiles. The source is `C:\Users\moham_f78sqay\Desktop\converted\final-mart-V1.csv` (55 columns); no live SQL connection is assumed.

| Folder | Purpose |
|---|---|
| `preprocessing/` | Validated V1 schema, feature contract, fold-fit transformations. |
| `training/` | Final Ordinal Logistic, XGBoost, CatBoost trainer; ignored `final_models/` fitted pipelines. |
| `testing_evaluation/` | Metrics and report builder; ignored `final_run/` audit. |
| `legacy_experiments/` | Historical priority 1/2, older label/cohort scripts, reports and ignored local artifacts. |

Run from the repository root:

```powershell
python backend/src/model/final_mart_prediction/training/train_final_mart_v1.py --algorithm all
python backend/src/model/youth_clustering/final_v1_kmeans.py
python backend/src/model/final_mart_prediction/testing_evaluation/build_final_report.py
```

The final hyperparameter criterion is youth-level **accuracy**. The binary labels are positive (original Q7 1/2) and negative (4/5); neutral and unresolved answers are excluded. All repeated scenario rows for a youth stay in one train/test partition and CV fold. The test metrics give each youth one vote after averaging that youth's scenario probabilities. Artifacts and audit JSON are local, ignored, and must be generated on the machine that runs the interactive frontend. Only open `.joblib` files from trusted local runs.
