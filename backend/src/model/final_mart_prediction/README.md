# Brain-Rot Final Analysis — Single-File Pipeline (`model.py`)

Self-contained ML & clustering analysis script (`model.py`) using only the 4 requested models (**K-Means**, **Ordinal Logistic Regression**, **Random Forest**, **XGBoost**) plus a majority-class Dummy baseline reference.

## How to Run

```powershell
python -m pip install -r requirements.txt
python model.py
```

Key outputs are generated in `output_final/`:
- `RESULTS_SUMMARY.md` — full organized Markdown report with 95% confidence intervals
- `report.json` — machine-readable summary and sanity checks
- `primary/` & `extreme/` — per-tier CSVs, confusion matrices (`confusion_*.png`), permutation importance plots (`importance_*.png`), `leakage_audit.png`, `model_comparison.png`, and saved `best_model_*.joblib`
- `kmeans_clusters.png`, `kmeans_cluster_profiles.csv`, `kmeans_cluster_top_features.csv`, `kmeans_pipeline.joblib`
