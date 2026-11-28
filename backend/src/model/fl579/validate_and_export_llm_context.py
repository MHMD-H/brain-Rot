from pathlib import Path
import json
import pandas as pd

OUT_DIR = Path(__file__).resolve().parent / "outputs"
ID_COLS = ["fact_id", "participant_key", "source_person_id"]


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
    grid_search_validation = {
        mart: {
            "best_k": result["best_k"],
            "best_cv_silhouette": result["best_silhouette"],
            "metrics_by_k": result["metrics_by_k"],
        }
        for mart, result in eval_report.items()
    }

    llm_payload = {
        "source": "FL579 (16-18 cohort)",
        "note": "Generated for downstream LLM cluster interpretation and user assignment.",
        "grid_search_validation": grid_search_validation,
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
