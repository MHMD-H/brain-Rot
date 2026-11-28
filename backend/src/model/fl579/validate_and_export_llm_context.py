from pathlib import Path
import json
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

OUT_DIR = Path(r"C:\Users\a\source\repos\MHMD-H\brain-Rot\backend\src\model\fl579\outputs")
ID_COLS = ["fact_id", "participant_key", "source_person_id"]


def check_holdout_stability(features_path: Path, cont_cols: list[str], k: int) -> dict:
    df = pd.read_csv(features_path, encoding="utf-8-sig")
    feat_cols = [c for c in df.columns if c not in ID_COLS]
    X = df[feat_cols].astype(float)

    X_train, X_test = train_test_split(X, test_size=0.2, random_state=42)

    scaler = StandardScaler()
    X_train_s = X_train.copy()
    X_test_s = X_test.copy()
    existing = [c for c in cont_cols if c in X.columns]

    X_train_s[existing] = scaler.fit_transform(X_train[existing])
    X_test_s[existing] = scaler.transform(X_test[existing])

    model = KMeans(n_clusters=k, random_state=42, n_init=20)
    train_labels = model.fit_predict(X_train_s)
    test_labels = model.predict(X_test_s)

    return {
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "train_silhouette": round(float(silhouette_score(X_train_s, train_labels)), 4),
        "test_silhouette": round(float(silhouette_score(X_test_s, test_labels)), 4),
        "test_cluster_distribution": {
            str(int(c)): round(float(cnt / len(test_labels) * 100), 2)
            for c, cnt in zip(*pd.Series(test_labels).value_counts().sort_index().items())
        }
        if False
        else {
            str(int(k_id)): round(float((test_labels == k_id).mean() * 100), 2)
            for k_id in sorted(set(test_labels))
        },
    }


def build_llm_context(merged_path: Path, cont_cols: list[str], ctx_col: str, top_n_features: int = 3) -> list[dict]:
    df = pd.read_csv(merged_path, encoding="utf-8-sig")
    exclude = set(ID_COLS + ["cluster", ctx_col])
    dummy_cols = [c for c in df.columns if c not in exclude and c not in cont_cols]

    briefs = []
    for c_id in sorted(df["cluster"].unique()):
        sub = df[df["cluster"] == c_id]
        means = {col: round(float(sub[col].mean()), 3) for col in cont_cols if col in sub.columns}
        top_cats = {
            col: round(float(sub[col].mean()), 3)
            for col in sorted(dummy_cols, key=lambda col: sub[col].mean(), reverse=True)[:top_n_features]
        }
        ctx_dist = (
            sub[ctx_col]
            .fillna("Missing / Unanswered")
            .value_counts(normalize=True)
            .round(3)
            .to_dict()
        )
        briefs.append({
            "cluster_id": int(c_id),
            "n_rows": int(len(sub)),
            "share_pct": round(float(len(sub) / len(df) * 100), 2),
            "continuous_means": means,
            "top_encoded_categories_share": top_cats,
            "wellbeing_context_distribution": ctx_dist,
        })
    return briefs


if __name__ == "__main__":
    eval_report = json.loads((OUT_DIR / "kmeans_evaluation_report.json").read_text(encoding="utf-8"))
    k_youth = eval_report["youth"]["best_k"]
    k_parent = eval_report["parent"]["best_k"]

    holdout = {
        "youth": check_holdout_stability(OUT_DIR / "youth_features.csv", ["age_years", "social_media_hours"], k_youth),
        "parent": check_holdout_stability(OUT_DIR / "parent_features.csv", ["reported_child_age", "total_screen_hours"], k_parent),
    }

    llm_payload = {
        "source": "FL579 (16-18 cohort)",
        "note": "Generated for downstream LLM cluster interpretation and user assignment.",
        "holdout_validation": holdout,
        "youth_clusters": build_llm_context(
            OUT_DIR / "youth_clustered_with_context.csv",
            ["age_years", "social_media_hours"],
            "q7_wellbeing_impact",
        ),
        "parent_clusters": build_llm_context(
            OUT_DIR / "parent_clustered_with_context.csv",
            ["reported_child_age", "total_screen_hours"],
            "parent_q6_wellbeing_impact",
        ),
    }

    (OUT_DIR / "llm_cluster_briefs.json").write_text(
        json.dumps(llm_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(json.dumps(llm_payload, indent=2, ensure_ascii=False))
