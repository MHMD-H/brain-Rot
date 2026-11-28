from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import davies_bouldin_score, silhouette_score
from sklearn.model_selection import KFold, ParameterGrid
from sklearn.preprocessing import StandardScaler

OUT_DIR = Path(__file__).resolve().parent / "outputs"
ID_COLS = ["fact_id", "participant_key", "source_person_id"]


def run_mart_clustering(
    mart_name: str,
    features_path: Path,
    context_path: Path,
    numeric_continuous_cols: list[str],
    context_desc_col: str,
    k_min: int = 2,
    k_max: int = 7,
) -> dict:
    df_feat = pd.read_csv(features_path, encoding="utf-8-sig")
    df_ctx = pd.read_csv(context_path, encoding="utf-8-sig")

    # فصل أعمدة الموديل عن أعمدة التتبع
    feature_cols = [c for c in df_feat.columns if c not in ID_COLS and c != context_desc_col]
    X_raw = df_feat[feature_cols].copy()

    # Scaling: توحيد مقياس المتغيرات المستمرة مع الحفاظ على باقي الفيتشرز الرقمية
    existing_cont = [c for c in numeric_continuous_cols if c in X_raw.columns]
    folds = KFold(n_splits=3, shuffle=True, random_state=42)

    metrics_by_k = []
    best_k = None
    best_sil = -1.0
    best_model = None
    best_scaler = None

    for params in ParameterGrid({"n_clusters": range(k_min, k_max + 1)}):
        k = params["n_clusters"]
        fold_scores = []
        for train_idx, validation_idx in folds.split(X_raw):
            X_train = X_raw.iloc[train_idx].astype(float).copy()
            X_validation = X_raw.iloc[validation_idx].astype(float).copy()
            if existing_cont:
                fold_scaler = StandardScaler()
                X_train[existing_cont] = fold_scaler.fit_transform(X_train[existing_cont])
                X_validation[existing_cont] = fold_scaler.transform(X_validation[existing_cont])
            fold_model = KMeans(init="k-means++", n_clusters=k, random_state=42, n_init=20)
            fold_model.fit(X_train)
            validation_labels = fold_model.predict(X_validation)
            if len(set(validation_labels)) > 1:
                fold_scores.append(float(silhouette_score(
                    X_validation, validation_labels, sample_size=min(1000, len(X_validation)), random_state=42
                )))

        scaler = StandardScaler()
        X_scaled = X_raw.astype(float).copy()
        if existing_cont:
            X_scaled[existing_cont] = scaler.fit_transform(X_scaled[existing_cont])
        model = KMeans(init="k-means++", n_clusters=k, random_state=42, n_init=20)
        labels = model.fit_predict(X_scaled)
        sil = float(silhouette_score(X_scaled, labels, sample_size=min(2000, len(X_scaled)), random_state=42))
        dbi = float(davies_bouldin_score(X_scaled, labels))
        inertia = float(model.inertia_)
        cv_sil = float(np.mean(fold_scores)) if fold_scores else -1.0

        metrics_by_k.append({
            "k": k,
            "inertia": round(inertia, 2),
            "silhouette_score": round(sil, 4),
            "cv_silhouette_score": round(cv_sil, 4),
            "cv_folds_scored": len(fold_scores),
            "davies_bouldin_index": round(dbi, 4),
        })

        if cv_sil > best_sil:
            best_sil = cv_sil
            best_k = k
            best_model = model
            best_scaler = scaler

    best_labels = best_model.predict(X_scaled)
    model_path = OUT_DIR / f"{mart_name}_kmeans.joblib"
    joblib.dump({
        "model": best_model,
        "scaler": best_scaler,
        "feature_columns": feature_cols,
        "continuous_columns": existing_cont,
    }, model_path)

    # حفظ المخرجات المرقّمة بالكلاستر
    assigned_df = df_feat.copy()
    assigned_df["cluster"] = best_labels
    assigned_df.to_csv(OUT_DIR / f"{mart_name}_clustered.csv", index=False, encoding="utf-8-sig")

    # دمج السياق لوصف الكلاسترز (للـ LLM لاحقاً)
    merged = assigned_df.merge(
        df_ctx[ID_COLS + [context_desc_col]],
        on=ID_COLS,
        how="left",
    )
    merged.to_csv(OUT_DIR / f"{mart_name}_clustered_with_context.csv", index=False, encoding="utf-8-sig")

    # بناء ملخص وصف لكل Cluster
    cluster_profiles = []
    for c_id in sorted(merged["cluster"].unique()):
        sub = merged[merged["cluster"] == c_id]
        cont_means = {
            col: round(float(sub[col].mean()), 3)
            for col in existing_cont
        }
        top_desc = (
            sub[context_desc_col]
            .fillna("Missing / Unanswered")
            .value_counts(normalize=True)
            .head(3)
            .round(3)
            .to_dict()
        )
        cluster_profiles.append({
            "cluster": int(c_id),
            "size": int(len(sub)),
            "share_pct": round(float(len(sub) / len(merged) * 100), 2),
            "means": cont_means,
            f"top_{context_desc_col}_shares": top_desc,
        })

    return {
        "mart": mart_name,
        "rows_clustered": int(len(assigned_df)),
        "num_features": len(feature_cols),
        "best_k": int(best_k),
        "model_artifact": model_path.name,
        "best_silhouette": round(best_sil, 4),
        "metrics_by_k": metrics_by_k,
        "cluster_profiles": cluster_profiles,
    }


if __name__ == "__main__":
    results = {
        "youth": run_mart_clustering(
            mart_name="youth",
            features_path=OUT_DIR / "youth_features.csv",
            context_path=OUT_DIR / "youth_context.csv",
            numeric_continuous_cols=["age_years", "social_media_hours"],
            context_desc_col="q7_wellbeing_impact",
        ),
        "parent": run_mart_clustering(
            mart_name="parent",
            features_path=OUT_DIR / "parent_features.csv",
            context_path=OUT_DIR / "parent_context.csv",
            numeric_continuous_cols=["reported_child_age", "total_screen_hours"],
            context_desc_col="parent_q6_wellbeing_impact",
        ),
    }

    report_file = OUT_DIR / "kmeans_evaluation_report.json"
    report_file.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(results, indent=2, ensure_ascii=False))
