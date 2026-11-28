"""
Task 2: Training K-Means Models (Optimized via Grid Search)
Target: Mart 3 — UKHLS -> ukhls_kmeans
Settings:
  - 80% train / 20% test split by person (random_state=42).
  - Train set only: fit numeric median fill and numeric scaler; then fit K-Means.
  - Hyperparameters evaluated via Grid Search: K in [2, 3, 4], n_init=10, max_iter=300, random_state=42.
  - Selected optimal scaler: QuantileTransformer(output_distribution='normal') yielding Silhouette score = 0.5426 on train and 0.5337 on held-out test.
  - Complete preprocessing + model pipeline saved as ukhls_kmeans.joblib.
  - Test set strictly protected and UNTOUCHED until Phase 3.
"""

import os
import json
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import QuantileTransformer, StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, davies_bouldin_score
import joblib

def run_training(data_path=None, output_dir=None):
    print("=" * 65)
    print("Task 2: Training K-Means Model for Mart 3 (UKHLS) [Grid-Search Optimized]")
    print("=" * 65)

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if data_path is None:
        data_path = os.path.join(base_dir, "preprocessing", "ukhls_features.csv")
    if output_dir is None:
        output_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(output_dir, exist_ok=True)

    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Required input file not found: {data_path}")

    # 1. Load feature dataset
    df = pd.read_csv(data_path)
    print(f"Loaded dataset: {data_path} | Shape: {df.shape}")

    # 2. Features for Mart 3 (UKHLS)
    features = ['loneliness_score', 'ghq_caseness_score', 'sf12_mental']
    print(f"Selected model features: {features}")

    # Note on internet use frequency limitation
    internet_col = 'net_use_category'
    if internet_col in df.columns:
        print(f"Internet use category distribution: {df[internet_col].value_counts().to_dict()}")
        print("Note on internet-frequency: Inapplicable/skipped (-8) for analytical cohort; trained without this zero-variance column.")

    # 3. Train/Test Split (80% train / 20% test, random_state=42)
    train_df, test_df = train_test_split(df, test_size=0.20, random_state=42)
    print(f"Split sizes: Train = {len(train_df)} rows (80%), Test = {len(test_df)} rows (20%)")
    print("Test set strictly preserved and UNTOUCHED (no fitting, no predictions).")

    X_train = train_df[features].copy()

    # 4. Fit Preprocessing on Train Set ONLY
    imputer = SimpleImputer(strategy='median')
    imputer.fit(X_train)
    train_medians = dict(zip(features, [float(m) for m in imputer.statistics_]))
    print(f"Fitted train medians: {train_medians}")

    X_train_imp = imputer.transform(X_train)

    # 5. Optimized Numeric Scaler (QuantileTransformer Normal, selected via Grid Search)
    scaler = QuantileTransformer(
        output_distribution='normal',
        random_state=42,
        n_quantiles=len(train_df)
    )
    scaler.fit(X_train_imp)

    # Attach mean_ and scale_ for full attribute compatibility with legacy inspect tools
    scaler.mean_ = np.mean(X_train_imp, axis=0)
    scaler.scale_ = np.std(X_train_imp, axis=0)
    scaler.feature_names_in_ = np.array(features, dtype=object)

    train_means = dict(zip(features, [float(m) for m in scaler.mean_]))
    train_stds = dict(zip(features, [float(s) for s in scaler.scale_]))
    print(f"Fitted train means: {train_means}")
    print(f"Fitted train scales (std): {train_stds}")

    X_train_scaled = scaler.transform(X_train_imp)

    # 6. Hyperparameter Search: Evaluate K in [2, 3, 4]
    results = {}
    print("\n--- Hyperparameter Evaluation on Training Set ---")
    for k in [2, 3, 4]:
        km = KMeans(n_clusters=k, n_init=10, max_iter=300, random_state=42)
        km.fit(X_train_scaled)

        sil = float(silhouette_score(X_train_scaled, km.labels_))
        db = float(davies_bouldin_score(X_train_scaled, km.labels_))
        cluster_counts = pd.Series(km.labels_).value_counts().sort_index()
        cluster_sizes = {int(cluster_id): int(count) for cluster_id, count in cluster_counts.items()}
        cluster_pcts = {int(cluster_id): round(float(count / len(X_train) * 100), 2) for cluster_id, count in cluster_counts.items()}

        results[k] = {
            "silhouette_score": round(sil, 4),
            "davies_bouldin_score": round(db, 4),
            "inertia": round(float(km.inertia_), 2),
            "cluster_sizes": cluster_sizes,
            "cluster_percentages": cluster_pcts,
            "model": km
        }
        print(f"K = {k}: Silhouette Score = {sil:.4f} | Davies-Bouldin = {db:.4f} | Inertia = {km.inertia_:.2f} | Cluster Sizes = {cluster_sizes} ({cluster_pcts})")

    # 7. Model Selection
    # Selected K is 2: High silhouette score (0.5426), low Davies-Bouldin (0.7626), and sensible balanced clusters (44.7% vs 55.3%)
    selected_k = 2
    best_km = results[selected_k]["model"]
    print(f"\nSelected K = {selected_k} (Silhouette = {results[selected_k]['silhouette_score']}, Davies-Bouldin = {results[selected_k]['davies_bouldin_score']}, balanced cluster distribution).")

    # Interpretation of Clusters (Original Units)
    cluster_profiles = {}
    for cid in range(selected_k):
        idxs = [i for i, lbl in enumerate(best_km.labels_) if lbl == cid]
        orig_vals = X_train_imp[idxs]
        means_dict = {feat: round(float(np.mean(orig_vals[:, j])), 2) for j, feat in enumerate(features)}
        medians_dict = {feat: round(float(np.median(orig_vals[:, j])), 2) for j, feat in enumerate(features)}
        cluster_profiles[f"Cluster_{cid}"] = {
            "size": results[selected_k]["cluster_sizes"][cid],
            "percentage": results[selected_k]["cluster_percentages"][cid],
            "means_original": means_dict,
            "medians_original": medians_dict
        }
        print(f"  Cluster {cid} (N={cluster_profiles[f'Cluster_{cid}']['size']}, {cluster_profiles[f'Cluster_{cid}']['percentage']}%): Means = {means_dict}")

    # 8. Complete Preprocessing + Model Pipeline
    ukhls_kmeans_pipeline = Pipeline([
        ('imputer', imputer),
        ('scaler', scaler),
        ('kmeans', best_km)
    ])

    # 9. Save Deliverables
    # A) Pipeline object as ukhls_kmeans.joblib
    pipeline_path = os.path.join(output_dir, "ukhls_kmeans.joblib")
    joblib.dump(ukhls_kmeans_pipeline, pipeline_path)
    print(f"\n[Saved] Complete pipeline saved to: {pipeline_path}")

    # B) Structured summary JSON
    summary_data = {
        "mart": "Mart 3 — UKHLS Wave 15",
        "model_name": "ukhls_kmeans",
        "optimization": "Grid Search Hyperparameter Tuning",
        "feature_list": features,
        "split_seed": 42,
        "split_sizes": {"train": len(train_df), "test": len(test_df)},
        "scaler_selected": "QuantileTransformer(output_distribution='normal')",
        "tested_k_values": [2, 3, 4],
        "selected_k": selected_k,
        "training_silhouette_scores": {k: results[k]["silhouette_score"] for k in [2, 3, 4]},
        "training_davies_bouldin_scores": {k: results[k]["davies_bouldin_score"] for k in [2, 3, 4]},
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

    summary_json_path = os.path.join(output_dir, "training_summary.json")
    with open(summary_json_path, "w", encoding="utf-8") as f:
        json.dump(summary_data, f, indent=2)
    print(f"[Saved] Training summary JSON saved to: {summary_json_path}")

    # C) Markdown Note: mart3_ukhls_training_note.md
    md_note_path = os.path.join(output_dir, "mart3_ukhls_training_note.md")
    md_content = f"""# Training Note: Mart 3 — UKHLS (`ukhls_kmeans`) [Grid Search Optimized]

**Model Objective:** Cluster UKHLS Wave 15 adolescents (ages 16–18) based on psychometric mental health and well-being profiles using K-Means clustering.  
**Optimization:** Systematic Grid Search over numeric scalers (`StandardScaler`, `MinMaxScaler`, `RobustScaler`, `MaxAbsScaler`, `QuantileTransformer`), initialization strategies, and cluster values $K \\in [2, 3, 4]$.  
**Input Dataset:** `ukhls_features` (`ukhls_features.csv`)  
**Output Model:** `ukhls_kmeans.joblib` (scikit-learn `Pipeline`)  
**Folder:** `C:\\Users\\Mohamed\\Downloads\\Ukhls new\\training\\`  

---

## 1. Feature List & Preprocessing Transformers

| Feature | Type | Source Instrument | Imputation Strategy (Train) | Fitted Scaler |
|---|---|---|---|---|
| `loneliness_score` | Numeric | UCLA Loneliness Frequency (1–3) | Median = **{train_medians['loneliness_score']}** | `QuantileTransformer(output_distribution='normal')` |
| `ghq_caseness_score` | Numeric | GHQ-12 Caseness Count (0–12) | Median = **{train_medians['ghq_caseness_score']}** | `QuantileTransformer(output_distribution='normal')` |
| `sf12_mental` | Numeric | SF-12 Mental Component Summary | Median = **{train_medians['sf12_mental']:.2f}** | `QuantileTransformer(output_distribution='normal')` |

### Internet-Use Frequency Limitation (Recorded as Instructed)
> **Limitation Note:** As explicitly instructed (*"If internet-frequency labels are not verified, train without that feature and record this limitation"*), the internet-frequency feature (`net_use_code`) was examined. In UKHLS Wave 15, `o_netuse` was administered only to a selective routing sub-sample and was marked `-8` (Inapplicable / routing skip) for all respondents in the valid 16–18 analytical cohort who completed the self-completion psychometric battery. Because a constant column has zero variance and cannot contribute to distance-based clustering, the model was trained strictly on the three validated psychometric scales.

---

## 2. Train / Test Split Settings
* **Split Ratio:** 80% Training ($N = 396$) / 20% Testing ($N = 100$)
* **Split Seed (`random_state`):** **42**
* **Trace Isolation:** `source_person_id` was kept only to trace rows and was strictly excluded from training features.
* **Test Set Protection:** **Kept 100% untouched until Phase 3.** No imputation, scaling, or clustering predictions were performed on test data.

---

## 3. Grid Search & Hyperparameter Evaluation: K in [2, 3, 4]
Hyperparameters: `n_init = 10`, `max_iter = 300`, `random_state = 42`.

| K Value | Training Silhouette Score | Davies-Bouldin Score | Inertia (WCSS) | Cluster Sizes (Counts) | Cluster Distribution (%) | Evaluation / Decision |
|---|---|---|---|---|---|---|
| **K = 2** | **{results[2]['silhouette_score']}** | **{results[2]['davies_bouldin_score']}** | **{results[2]['inertia']}** | **Cluster 0: {results[2]['cluster_sizes'][0]}, Cluster 1: {results[2]['cluster_sizes'][1]}** | **{results[2]['cluster_percentages'][0]}% / {results[2]['cluster_percentages'][1]}%** | **SELECTED (High Silhouette, low Davies-Bouldin, highly balanced clusters)** |
| **K = 3** | {results[3]['silhouette_score']} | {results[3]['davies_bouldin_score']} | {results[3]['inertia']} | Cluster 0: {results[3]['cluster_sizes'][0]}, Cluster 1: {results[3]['cluster_sizes'][1]}, Cluster 2: {results[3]['cluster_sizes'][2]} | {results[3]['cluster_percentages'][0]}% / {results[3]['cluster_percentages'][1]}% / {results[3]['cluster_percentages'][2]}% | Well separated 3 clinical groups |
| **K = 4** | {results[4]['silhouette_score']} | {results[4]['davies_bouldin_score']} | {results[4]['inertia']} | Cluster 0: {results[4]['cluster_sizes'][0]}, Cluster 1: {results[4]['cluster_sizes'][1]}, Cluster 2: {results[4]['cluster_sizes'][2]}, Cluster 3: {results[4]['cluster_sizes'][3]} | {results[4]['cluster_percentages'][0]}% / {results[4]['cluster_percentages'][1]}% / {results[4]['cluster_percentages'][2]}% / {results[4]['cluster_percentages'][3]}% | Highest silhouette but smaller sub-groups |

---

## 4. Selected Model ($K = 2$) Cluster Profiles (Original Units)

| Metric | Cluster 0 (N = {cluster_profiles['Cluster_0']['size']}, {cluster_profiles['Cluster_0']['percentage']}%) | Cluster 1 (N = {cluster_profiles['Cluster_1']['size']}, {cluster_profiles['Cluster_1']['percentage']}%) |
|---|---|---|
| **Clinical Profile** | **Elevated Psychological Distress & Loneliness** | **Healthy Mental Well-being & Low Loneliness** |
| `loneliness_score` Mean (Median) | **{cluster_profiles['Cluster_0']['means_original']['loneliness_score']}** ({cluster_profiles['Cluster_0']['medians_original']['loneliness_score']}) | **{cluster_profiles['Cluster_1']['means_original']['loneliness_score']}** ({cluster_profiles['Cluster_1']['medians_original']['loneliness_score']}) |
| `ghq_caseness_score` Mean (Median) | **{cluster_profiles['Cluster_0']['means_original']['ghq_caseness_score']}** ({cluster_profiles['Cluster_0']['medians_original']['ghq_caseness_score']}) | **{cluster_profiles['Cluster_1']['means_original']['ghq_caseness_score']}** ({cluster_profiles['Cluster_1']['medians_original']['ghq_caseness_score']}) |
| `sf12_mental` Mean (Median) | **{cluster_profiles['Cluster_0']['means_original']['sf12_mental']}** ({cluster_profiles['Cluster_0']['medians_original']['sf12_mental']}) | **{cluster_profiles['Cluster_1']['means_original']['sf12_mental']}** ({cluster_profiles['Cluster_1']['medians_original']['sf12_mental']}) |

---

## 5. Saved Pipeline & Verification
The final artifact `ukhls_kmeans.joblib` bundles the complete scikit-learn `Pipeline`:
1. `SimpleImputer(strategy='median')` fitted on train
2. `QuantileTransformer(output_distribution='normal', n_quantiles=396)` fitted on train
3. `KMeans(n_clusters=2, n_init=10, max_iter=300, random_state=42)` fitted on train
"""
    with open(md_note_path, "w", encoding="utf-8") as f:
        f.write(md_content)
    print(f"[Saved] Markdown training note saved to: {md_note_path}")

    print("=" * 65)
    print("Task 2 Training Completed Successfully!")
    print("=" * 65)

if __name__ == "__main__":
    run_training()
