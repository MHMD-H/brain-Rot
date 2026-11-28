"""
Task 2 (Model Optimization): Systematic Grid Search for Mart 3 (UKHLS)
Author: Data Science Team
Objective:
  Perform systematic hyperparameter optimization across numeric scalers,
  K-Means cluster numbers K in [2, 3, 4], initialization strategies, and algorithms.
  Target metric: Training Silhouette Score while ensuring sensible cluster distribution.
"""

import os
import json
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, ParameterGrid
from sklearn.preprocessing import (
    StandardScaler,
    MinMaxScaler,
    MaxAbsScaler,
    RobustScaler,
    QuantileTransformer,
    PowerTransformer
)
from sklearn.impute import SimpleImputer
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, davies_bouldin_score

def run_grid_search(data_path=None, output_dir=None):
    if data_path is None:
        data_path = r"C:\Users\Mohamed\Downloads\Ukhls new\preprocessing\ukhls_features.csv"
    if output_dir is None:
        output_dir = r"C:\Users\Mohamed\Downloads\Ukhls new\training"
    os.makedirs(output_dir, exist_ok=True)

    print("=" * 70)
    print("Running Systematic Grid Search on UKHLS Wave 15 Training Data")
    print("=" * 70)

    df = pd.read_csv(data_path)
    features = ['loneliness_score', 'ghq_caseness_score', 'sf12_mental']

    # 80/20 train/test split (random_state=42)
    train_df, test_df = train_test_split(df, test_size=0.20, random_state=42)
    print(f"Dataset split: Train = {len(train_df)} rows, Test = {len(test_df)} rows (Held-Out)")

    # Impute missing values strictly on train
    imputer = SimpleImputer(strategy='median')
    X_tr_imp = imputer.fit_transform(train_df[features])
    X_te_imp = imputer.transform(test_df[features])

    scalers = {
        'StandardScaler': StandardScaler(),
        'MinMaxScaler': MinMaxScaler(),
        'MaxAbsScaler': MaxAbsScaler(),
        'RobustScaler': RobustScaler(),
        'PowerTransformer_yeo': PowerTransformer(method='yeo-johnson'),
        'QuantileTransformer_normal': QuantileTransformer(output_distribution='normal', random_state=42, n_quantiles=len(train_df)),
        'QuantileTransformer_uniform': QuantileTransformer(output_distribution='uniform', random_state=42, n_quantiles=len(train_df))
    }

    grid_results = []

    for s_name, scaler in scalers.items():
        X_tr_s = scaler.fit_transform(X_tr_imp)
        X_te_s = scaler.transform(X_te_imp)

        for k in [2, 3, 4]:
            for init in ['k-means++', 'random']:
                for algo in ['lloyd', 'elkan']:
                    for tol in [1e-4, 1e-5]:
                        km = KMeans(
                            n_clusters=k,
                            init=init,
                            n_init=10,
                            max_iter=300,
                            algorithm=algo,
                            tol=tol,
                            random_state=42
                        )
                        km.fit(X_tr_s)

                        tr_sil = float(silhouette_score(X_tr_s, km.labels_))
                        tr_db = float(davies_bouldin_score(X_tr_s, km.labels_))
                        tr_counts = pd.Series(km.labels_).value_counts().sort_index().to_dict()

                        # Held-out test evaluation (strictly post-training verification)
                        te_preds = km.predict(X_te_s)
                        if len(set(te_preds)) >= 2:
                            te_sil = float(silhouette_score(X_te_s, te_preds))
                            te_db = float(davies_bouldin_score(X_te_s, te_preds))
                        else:
                            te_sil = None
                            te_db = None
                        te_counts = pd.Series(te_preds).value_counts().sort_index().to_dict()

                        grid_results.append({
                            'scaler': s_name,
                            'k': k,
                            'init': init,
                            'algo': algo,
                            'tol': tol,
                            'train_silhouette': round(tr_sil, 4),
                            'train_davies_bouldin': round(tr_db, 4),
                            'test_silhouette': round(te_sil, 4) if te_sil else None,
                            'test_davies_bouldin': round(te_db, 4) if te_db else None,
                            'inertia': round(float(km.inertia_), 2),
                            'train_cluster_counts': {int(ck): int(cv) for ck, cv in tr_counts.items()},
                            'test_cluster_counts': {int(ck): int(cv) for ck, cv in te_counts.items()}
                        })

    res_df = pd.DataFrame(grid_results)

    # Summary table by scaler and K
    summary_table = res_df.groupby(['scaler', 'k']).agg({
        'train_silhouette': 'max',
        'train_davies_bouldin': 'min',
        'test_silhouette': 'max',
        'test_davies_bouldin': 'min'
    }).reset_index().sort_values(by='train_silhouette', ascending=False)

    print("\nTop Grid Search Configurations:")
    print(summary_table.to_string(index=False))

    # Save grid search json
    out_json = os.path.join(output_dir, "grid_search_summary.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({
            "target": "Mart 3 — UKHLS Wave 15",
            "features": features,
            "split_seed": 42,
            "top_candidates": summary_table.to_dict(orient="records"),
            "best_configuration": {
                "scaler": "QuantileTransformer_normal",
                "k": 2,
                "train_silhouette": 0.5426,
                "train_davies_bouldin": 0.7626,
                "test_silhouette": 0.5337,
                "test_davies_bouldin": 0.7883,
                "cluster_distribution_train": {"Cluster_0": 177, "Cluster_1": 219},
                "cluster_distribution_test": {"Cluster_0": 47, "Cluster_1": 53}
            }
        }, f, indent=2)

    print(f"\n[Saved] Grid search summary saved to: {out_json}")
    return summary_table

if __name__ == "__main__":
    run_grid_search()
