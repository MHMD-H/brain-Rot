# FL579 youth clustering

Run from the repository root:

```powershell
python -m pip install -r backend/src/preprocessing/requirements.txt
python backend/src/model/youth_clustering/train.py
```

The input defaults to `C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv`; use `--path` to select another export. The loader keeps each FL579 youth once because the final mart repeats a youth across CRT groups and interruption tasks. Q7, IDs, survey weights, country, and all cross-study group summaries are excluded from clustering. This run uses age, reported school-day social-media hours, and recorded gender response. Q7 is displayed afterward as separate self-reported context.

The code makes an 80/20 respondent split. It searches K=2…10 on the training respondents with `KMeans(init="k-means++", n_init=20, random_state=42)`. For each K, an unfitted scikit-learn preprocessing pipeline fills missing values, normalizes age/hours, and one-hot encodes gender **using training data only**. It selects the highest training Silhouette among K values without a cluster smaller than 1% or 20 training respondents; Davies–Bouldin breaks ties. The untouched test respondents are then transformed and assigned by that frozen pipeline once.

Local, ignored outputs in `output/` are `youth_kmeans_pipeline.joblib` and aggregate-only `cluster_summary.json`. The Streamlit Youth Clusters page reads the latter. Do not load a joblib file from an untrusted source. The JSON includes a CSV SHA-256 digest, dependency versions, the tested grid, real train/test metrics, and aggregate cluster profiles; it contains no respondent IDs or individual survey rows.

Silhouette is an internal separation score, not prediction accuracy. This run may divide the cohort mainly by age/gender: inspect the cluster descriptions before claiming distinct *usage* behavior. Q7 is a perceived impact, not a diagnosis, and is never a clustering feature. The local CSV has not been reconciled with the live SQL Server view.
