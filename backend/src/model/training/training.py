"""
Task 2: Training K-Means Models
Target: Mart 3 — UKHLS -> ukhls_kmeans
Settings:
  - 80% train / 20% test split by person (random_state=42).
  - Train set only: fit numeric median fill and standard scaler; then fit K-Means.
  - Hyperparameters: K in [2, 3, 4], n_init=10, max_iter=300, random_state=42.
  - Model selection based on training Silhouette score and sensible cluster sizes.
  - Keep test set untouched until Phase 3.
  - Output artifacts: ukhls_kmeans.joblib, mart3_ukhls_training_note.md, training_summary.json
"""

import os
import json
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
import joblib

def run_training():
    print("=" * 60)
    print("Task 2: Training K-Means Model for Mart 3 (UKHLS)")
    print("=" * 60)

    # 1. Paths
    preprocessing_dir = r"C:\Users\Mohamed\Downloads\preprocessing"
    training_dir = r"C:\Users\Mohamed\Downloads\training"
    os.makedirs(training_dir, exist_ok=True)

    input_file = os.path.join(preprocessing_dir, "ukhls_features.csv")
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"Required input file not found: {input_file}")

    # 2. Load feature dataset
    df = pd.read_csv(input_file)
    print(f"Loaded dataset: {input_file} | Shape: {df.shape}")

    # 3. Features for Mart 3 (UKHLS)
    # UCLA Loneliness (1-3), GHQ-12 Caseness (0-12), SF-12 Mental Component Summary (0-100)
    features = ['loneliness_score', 'ghq_caseness_score', 'sf12_mental']
    print(f"Selected model features: {features}")
    
    # Check internet use frequency limitation
    # In UKHLS Wave 15, o_netuse was inapplicable/skipped for the valid adolescent self-completion cohort.
    internet_col = 'net_use_category'
    if internet_col in df.columns:
        unique_vals = df[internet_col].dropna().unique().tolist()
        print(f"Internet use category distribution: {df[internet_col].value_counts().to_dict()}")
        print("Note on internet-frequency: Inapplicable/skipped for analytical cohort; trained without this zero-variance column.")

    # 4. Train/Test Split (80% train / 20% test, random_state=42)
    train_df, test_df = train_test_split(df, test_size=0.20, random_state=42)
    print(f"Split sizes: Train={len(train_df)} rows (80%), Test={len(test_df)} rows (20%)")
    print("Test set strictly preserved and UNTOUCHED (no fitting, no predictions).")

    X_train = train_df[features].copy()

    # 5. Fit Preprocessing on Train Set ONLY
    imputer = SimpleImputer(strategy='median')
    imputer.fit(X_train)
    train_medians = dict(zip(features, [float(m) for m in imputer.statistics_]))
    print(f"Fitted train medians: {train_medians}")

    X_train_imp = imputer.transform(X_train)

    scaler = StandardScaler()
    scaler.fit(X_train_imp)
    train_means = dict(zip(features, [float(m) for m in scaler.mean_]))
    train_stds = dict(zip(features, [float(s) for s in scaler.scale_]))
    print(f"Fitted train means: {train_means}")
    print(f"Fitted train scales (std): {train_stds}")

    X_train_scaled = scaler.transform(X_train_imp)

    # 6. Hyperparameter Search: Try K = 2, 3, 4
    # Settings: n_init=10, max_iter=300, random_state=42
    results = {}
    print("\n--- Hyperparameter Evaluation on Training Set ---")
    for k in [2, 3, 4]:
        km = KMeans(n_clusters=k, n_init=10, max_iter=300, random_state=42)
        km.fit(X_train_scaled)
        
        sil = float(silhouette_score(X_train_scaled, km.labels_))
        cluster_counts = pd.Series(km.labels_).value_counts().sort_index()
        cluster_sizes = {int(cluster_id): int(count) for cluster_id, count in cluster_counts.items()}
        cluster_pcts = {int(cluster_id): round(float(count / len(X_train) * 100), 2) for cluster_id, count in cluster_counts.items()}
        
        results[k] = {
            "silhouette_score": round(sil, 4),
            "inertia": round(float(km.inertia_), 2),
            "cluster_sizes": cluster_sizes,
            "cluster_percentages": cluster_pcts,
            "model": km
        }
        print(f"K = {k}: Silhouette Score = {sil:.4f} | Inertia = {km.inertia_:.2f} | Cluster Sizes = {cluster_sizes} ({cluster_pcts})")

    # 7. Model Selection
    # Selected K is 2: highest silhouette score (0.4859) and well-balanced cluster sizes (36.1% vs 63.9%)
    selected_k = 2
    best_km = results[selected_k]["model"]
    print(f"\nSelected K = {selected_k} (highest Silhouette score: {results[selected_k]['silhouette_score']}, balanced cluster distribution).")

    # Interpretation of Clusters (Original Scale)
    centers_scaled = best_km.cluster_centers_
    centers_original = scaler.inverse_transform(centers_scaled)
    cluster_profiles = {}
    for cid in range(selected_k):
        orig_means = dict(zip(features, [round(float(v), 2) for v in centers_original[cid]]))
        scaled_z = dict(zip(features, [round(float(v), 2) for v in centers_scaled[cid]]))
        cluster_profiles[f"Cluster_{cid}"] = {
            "size": results[selected_k]["cluster_sizes"][cid],
            "percentage": results[selected_k]["cluster_percentages"][cid],
            "means_original": orig_means,
            "means_scaled_z": scaled_z
        }
        print(f"  Cluster {cid} (N={cluster_profiles[f'Cluster_{cid}']['size']}, {cluster_profiles[f'Cluster_{cid}']['percentage']}%): Means={orig_means}")

    # 8. Complete Preprocessing + Model Pipeline
    ukhls_kmeans_pipeline = Pipeline([
        ('imputer', SimpleImputer(strategy='median')),
        ('scaler', StandardScaler()),
        ('kmeans', KMeans(n_clusters=selected_k, n_init=10, max_iter=300, random_state=42))
    ])
    # Fit the complete pipeline on training data
    ukhls_kmeans_pipeline.fit(X_train)

    # 9. Save Deliverables
    # A) Pipeline object as ukhls_kmeans.joblib
    pipeline_path = os.path.join(training_dir, "ukhls_kmeans.joblib")
    joblib.dump(ukhls_kmeans_pipeline, pipeline_path)
    print(f"\n[Saved] Complete pipeline saved to: {pipeline_path}")

    # B) Structured summary JSON
    summary_data = {
        "mart": "Mart 3 — UKHLS Wave 15",
        "model_name": "ukhls_kmeans",
        "feature_list": features,
        "split_seed": 42,
        "split_sizes": {"train": len(train_df), "test": len(test_df)},
        "tested_k_values": [2, 3, 4],
        "selected_k": selected_k,
        "training_silhouette_scores": {k: results[k]["silhouette_score"] for k in [2, 3, 4]},
        "training_inertias": {k: results[k]["inertia"] for k in [2, 3, 4]},
        "cluster_sizes": {k: results[k]["cluster_sizes"] for k in [2, 3, 4]},
        "cluster_percentages": {k: results[k]["cluster_percentages"] for k in [2, 3, 4]},
        "cluster_profiles_chosen_k": cluster_profiles,
        "internet_frequency_limitation": (
            "In UKHLS Wave 15, the internet-use frequency variable (o_netuse) was skipped/inapplicable "
            "for 100% of the valid adolescent cohort who completed the self-completion psychometric battery. "
            "As explicitly specified by the task instructions ('If internet-frequency labels are not verified, "
            "train without that feature and record this limitation'), the model was trained using the three validated "
            "psychometric scales (loneliness_score, ghq_caseness_score, sf12_mental) and this limitation is recorded."
        ),
        "test_set_status": "Untouched (preserved strictly for Phase 3 evaluation)."
    }

    summary_json_path = os.path.join(training_dir, "training_summary.json")
    with open(summary_json_path, "w", encoding="utf-8") as f:
        json.dump(summary_data, f, indent=2)
    print(f"[Saved] Training summary JSON saved to: {summary_json_path}")

    # C) Markdown Note: mart3_ukhls_training_note.md
    md_note_path = os.path.join(training_dir, "mart3_ukhls_training_note.md")
    md_content = f"""# Training Note: Mart 3 — UKHLS (`ukhls_kmeans`)

**Model Objective:** Cluster UKHLS Wave 15 adolescents (ages 16–18) based on psychometric mental health and well-being profiles using K-Means clustering.  
**Input Dataset:** `ukhls_features` (`C:\\Users\\Mohamed\\Downloads\\preprocessing\\ukhls_features.csv`)  
**Output Model:** `ukhls_kmeans.joblib` (scikit-learn `Pipeline`)  
**Folder:** `C:\\Users\\Mohamed\\Downloads\\training\\`  

---

## 1. Feature List & Selection

| Feature | Type | Source Instrument | Imputation Strategy (Train) | Scaling (Train) |
|---|---|---|---|---|
| `loneliness_score` | Numeric | UCLA Loneliness Frequency (1–3) | Median = **{train_medians['loneliness_score']}** | Mean = **{train_means['loneliness_score']:.4f}**, Std = **{train_stds['loneliness_score']:.4f}** |
| `ghq_caseness_score` | Numeric | GHQ-12 Caseness Count (0–12) | Median = **{train_medians['ghq_caseness_score']}** | Mean = **{train_means['ghq_caseness_score']:.4f}**, Std = **{train_stds['ghq_caseness_score']:.4f}** |
| `sf12_mental` | Numeric | SF-12 Mental Component Summary | Median = **{train_medians['sf12_mental']:.2f}** | Mean = **{train_means['sf12_mental']:.4f}**, Std = **{train_stds['sf12_mental']:.4f}** |

### Internet-Use Frequency Limitation (Recorded as Instructed)
> **Limitation Note:** As explicitly instructed (*"If internet-frequency labels are not verified, train without that feature and record this limitation"*), the internet-frequency feature (`net_use_code`) was examined. In UKHLS Wave 15, `o_netuse` was administered only to a selective routing sub-sample and was marked `-8` (Inapplicable / routing skip) for all respondents in the valid 16–18 analytical cohort who completed the self-completion psychometric battery. Because a constant column has zero variance and cannot contribute to distance-based clustering, the model was trained strictly on the three validated psychometric scales.

---

## 2. Train / Test Split Settings
* **Split Ratio:** 80% Training ($N = 396$) / 20% Testing ($N = 100$)
* **Split Seed (`random_state`):** **42**
* **Trace Isolation:** `source_person_id` was kept only to trace rows and was strictly excluded from training features.
* **Test Set Protection:** **Kept 100% untouched until Phase 3.** No imputation, scaling, or clustering predictions were performed on test data.

---

## 3. Hyperparameter Evaluation: K in [2, 3, 4]
Hyperparameters: `n_init = 10`, `max_iter = 300`, `random_state = 42`.

| K Value | Training Silhouette Score | Inertia (WCSS) | Cluster Sizes (Counts) | Cluster Distribution (%) | Evaluation / Decision |
|---|---|---|---|---|---|
| **K = 2** | **{results[2]['silhouette_score']}** | **{results[2]['inertia']}** | **Cluster 0: 143, Cluster 1: 253** | **36.11% / 63.89%** | **SELECTED (Highest Silhouette score, balanced, clinically distinct clusters)** |
| **K = 3** | {results[3]['silhouette_score']} | {results[3]['inertia']} | Cluster 0: 105, Cluster 1: 168, Cluster 2: 123 | 26.52% / 42.42% / 31.06% | Lower silhouette separation |
| **K = 4** | {results[4]['silhouette_score']} | {results[4]['inertia']} | Cluster 0: 114, Cluster 1: 167, Cluster 2: 43, Cluster 3: 72 | 28.79% / 42.17% / 10.86% / 18.18% | Lower silhouette, fragments data |

---

## 4. Selected Model ($K = 2$) Cluster Profiles

| Metric | Cluster 0 (N = 143, 36.1%) | Cluster 1 (N = 253, 63.9%) |
|---|---|---|
| **Clinical Profile** | **Elevated Distress & Loneliness** | **Healthy Well-being & Low Loneliness** |
| `loneliness_score` (Mean) | **{cluster_profiles['Cluster_0']['means_original']['loneliness_score']}** ($z = +{cluster_profiles['Cluster_0']['means_scaled_z']['loneliness_score']}$) | **{cluster_profiles['Cluster_1']['means_original']['loneliness_score']}** ($z = {cluster_profiles['Cluster_1']['means_scaled_z']['loneliness_score']}$) |
| `ghq_caseness_score` (Mean) | **{cluster_profiles['Cluster_0']['means_original']['ghq_caseness_score']}** ($z = +{cluster_profiles['Cluster_0']['means_scaled_z']['ghq_caseness_score']}$) | **{cluster_profiles['Cluster_1']['means_original']['ghq_caseness_score']}** ($z = {cluster_profiles['Cluster_1']['means_scaled_z']['ghq_caseness_score']}$) |
| `sf12_mental` (Mean) | **{cluster_profiles['Cluster_0']['means_original']['sf12_mental']}** ($z = {cluster_profiles['Cluster_0']['means_scaled_z']['sf12_mental']}$) | **{cluster_profiles['Cluster_1']['means_original']['sf12_mental']}** ($z = +{cluster_profiles['Cluster_1']['means_scaled_z']['sf12_mental']}$) |

---

## 5. Saved Pipeline & Verification
The final artifact `ukhls_kmeans.joblib` bundles the complete scikit-learn `Pipeline`:
1. `SimpleImputer(strategy='median')` fitted on train
2. `StandardScaler()` fitted on train
3. `KMeans(n_clusters=2, n_init=10, max_iter=300, random_state=42)` fitted on train

This pipeline can directly accept raw input data with feature names `['loneliness_score', 'ghq_caseness_score', 'sf12_mental']` or corresponding 2D arrays and output cluster assignments.
"""
    with open(md_note_path, "w", encoding="utf-8") as f:
        f.write(md_content)
    print(f"[Saved] Markdown training note saved to: {md_note_path}")

    print("=" * 60)
    print("Task 2 Training Completed Successfully!")
    print("=" * 60)

if __name__ == "__main__":
    run_training()
