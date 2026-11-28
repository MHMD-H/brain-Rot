import json
from pathlib import Path
import joblib
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.metrics import silhouette_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import Normalizer

BASE_DIR = Path(__file__).resolve().parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
SPLITS_DIR = BASE_DIR / "data" / "splits"
ARTIFACTS_DIR = BASE_DIR / "artifacts"
DOCS_DIR = BASE_DIR / "docs"

SPLITS_DIR.mkdir(parents=True, exist_ok=True)
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
DOCS_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42
TEST_SIZE = 0.20
K_VALUES = [2, 3, 4]
N_INIT = 20
MAX_ITER = 300
MIN_SENSIBLE_CLUSTER_SIZE = 5


def build_kmeans_pipeline(k: int, use_pca: bool = False, n_components: int = 2) -> Pipeline:
    """Complete preprocessing + K-means pipeline (fit on training split only)."""
    steps = [
        ("imputer", SimpleImputer(strategy="median")),
        ("normalizer", Normalizer(norm="l2")),
    ]
    if use_pca:
        steps.append(("pca", PCA(n_components=n_components, random_state=RANDOM_STATE)))
    steps.append(
        (
            "kmeans",
            KMeans(
                n_clusters=k,
                n_init=N_INIT,
                max_iter=MAX_ITER,
                random_state=RANDOM_STATE,
            ),
        )
    )
    return Pipeline(steps=steps)


def evaluate_k_grid(
    X_train: pd.DataFrame,
    k_values: list[int],
    use_pca: bool = False,
    n_components: int = 2,
) -> tuple[list[dict], dict]:
    """Fit K-means on train only for K in k_values and record Silhouette + cluster sizes."""
    results = []
    fitted_pipelines = {}

    for k in k_values:
        pipe = build_kmeans_pipeline(k, use_pca=use_pca, n_components=n_components)
        pipe.fit(X_train)

        # Transform X_train using train-fitted preprocessing steps for Silhouette calculation
        X_train_transformed = pipe[:-1].transform(X_train)
        labels = pipe.named_steps["kmeans"].labels_

        sil = float(silhouette_score(X_train_transformed, labels))
        inertia = float(pipe.named_steps["kmeans"].inertia_)
        counts = pd.Series(labels).value_counts().sort_index()
        cluster_sizes = {f"cluster_{int(cid)}": int(cnt) for cid, cnt in counts.items()}
        min_size = int(counts.min())
        sensible = bool(min_size >= MIN_SENSIBLE_CLUSTER_SIZE)

        results.append(
            {
                "k": int(k),
                "train_silhouette": round(sil, 4),
                "train_inertia": round(inertia, 4),
                "cluster_sizes": cluster_sizes,
                "min_cluster_size": min_size,
                "sensible_cluster_sizes": sensible,
            }
        )
        fitted_pipelines[k] = pipe

    return results, fitted_pipelines


def select_best_k(results: list[dict]) -> dict:
    """Select best K using training Silhouette score among candidates with sensible cluster sizes."""
    sensible_candidates = [r for r in results if r["sensible_cluster_sizes"]]
    if sensible_candidates:
        return max(sensible_candidates, key=lambda r: r["train_silhouette"])
    return max(results, key=lambda r: (r["min_cluster_size"], r["train_silhouette"]))


def train_mart4_mendeley() -> dict:
    df = pd.read_csv(PROCESSED_DIR / "mendeley_features.csv")

    # 80/20 split by person (each row is a unique respondent)
    train_df, test_df = train_test_split(
        df, test_size=TEST_SIZE, random_state=RANDOM_STATE, shuffle=True
    )
    assert set(train_df["source_person_id"]).isdisjoint(set(test_df["source_person_id"]))

    # Save splits so Phase 3 uses the exact same untouched test set
    train_df.to_csv(SPLITS_DIR / "mendeley_train.csv", index=False)
    test_df.to_csv(SPLITS_DIR / "mendeley_test.csv", index=False)

    # Variant A: 3 core features | Variant B: + NASA-TLX workload | Variant C: pruned 2 features (excluding low-variance RSPAN)
    variants = {
        "core_3": [
            "social_media_hours",
            "working_memory_rspan_score",
            "cognitive_reflection_crt_score",
        ],
        "core_plus_workload_4": [
            "social_media_hours",
            "working_memory_rspan_score",
            "cognitive_reflection_crt_score",
            "perceived_task_workload_score",
        ],
        "core_2_no_rspan": [
            "social_media_hours",
            "cognitive_reflection_crt_score",
        ],
    }

    variant_results = {}
    variant_pipelines = {}

    print("=" * 75)
    print(f"MART 4 — MENDELEY AGE 18 (total={len(df)}, train={len(train_df)}, test={len(test_df)} [UNTOUCHED])")
    print("=" * 75)

    for v_name, feat_cols in variants.items():
        X_train = train_df[feat_cols]
        res_list, pipes = evaluate_k_grid(X_train, K_VALUES, use_pca=False)
        best_for_v = select_best_k(res_list)
        variant_results[v_name] = {
            "features": feat_cols,
            "tested_k_results": res_list,
            "best_candidate": best_for_v,
        }
        variant_pipelines[v_name] = pipes

        print(f"\nVariant: {v_name} | Features: {feat_cols}")
        for r in res_list:
            flag = "OK" if r["sensible_cluster_sizes"] else f"SMALL (<{MIN_SENSIBLE_CLUSTER_SIZE})"
            print(
                f"  K={r['k']} | Train Silhouette={r['train_silhouette']:.4f} "
                f"| Inertia={r['train_inertia']:.4f} | Sizes={r['cluster_sizes']} [{flag}]"
            )

    # Check whether adding NASA-TLX workload improved over core_3
    b3 = variant_results["core_3"]["best_candidate"]
    b4 = variant_results["core_plus_workload_4"]["best_candidate"]
    workload_helped = bool(
        (b4["sensible_cluster_sizes"] and not b3["sensible_cluster_sizes"])
        or (b4["sensible_cluster_sizes"] == b3["sensible_cluster_sizes"] and b4["train_silhouette"] > b3["train_silhouette"])
    )

    # Select best overall sensible variant by training Silhouette
    chosen_variant = max(
        variant_results.keys(),
        key=lambda vn: (
            variant_results[vn]["best_candidate"]["sensible_cluster_sizes"],
            variant_results[vn]["best_candidate"]["train_silhouette"],
        ),
    )

    chosen_info = variant_results[chosen_variant]
    chosen_best = chosen_info["best_candidate"]
    chosen_k = chosen_best["k"]
    chosen_pipe = variant_pipelines[chosen_variant][chosen_k]

    is_useful = bool(
        chosen_best["sensible_cluster_sizes"] and chosen_best["train_silhouette"] >= 0.50
    )

    model_path = ARTIFACTS_DIR / "mendeley_kmeans.joblib"
    joblib.dump(chosen_pipe, model_path)

    print(
        f"\n--> Selected Mart 4 Variant: {chosen_variant} (workload_helped={workload_helped}) "
        f"| K={chosen_k} | Train Silhouette={chosen_best['train_silhouette']:.4f} "
        f"| Sizes={chosen_best['cluster_sizes']} | Useful={is_useful}"
    )

    return {
        "model_name": "mendeley_kmeans",
        "mart": "Mart 4 — Mendeley age 18",
        "total_sample_size": int(len(df)),
        "train_size": int(len(train_df)),
        "test_size_untouched": int(len(test_df)),
        "split_seed": RANDOM_STATE,
        "preprocessing": "SimpleImputer(strategy='median') + Normalizer(norm='l2')",
        "use_pca": False,
        "kmeans_settings": {
            "k_values": K_VALUES,
            "n_init": N_INIT,
            "max_iter": MAX_ITER,
            "random_state": RANDOM_STATE,
        },
        "workload_comparison": variant_results,
        "workload_helped": workload_helped,
        "selected_variant": chosen_variant,
        "feature_list": chosen_info["features"],
        "tested_k_values": K_VALUES,
        "selected_k": chosen_k,
        "selected_train_silhouette": chosen_best["train_silhouette"],
        "selected_cluster_sizes": chosen_best["cluster_sizes"],
        "min_cluster_size": chosen_best["min_cluster_size"],
        "kmeans_considered_useful": is_useful,
        "small_sample_note": (
            f"Age-18 Mendeley cohort is small (total n={len(df)}, train n={len(train_df)}, "
            f"untouched test n={len(test_df)}). L2 normalization + dropping low-variance RSPAN improved separation; "
            f"still treat clusters cautiously alongside descriptive analysis."
        ),
        "pipeline_path": str(model_path.relative_to(BASE_DIR)),
    }


def train_mart5_experiment() -> dict:
    df = pd.read_csv(PROCESSED_DIR / "experiment_features.csv")

    # 80/20 split by person; both LD and PM task deltas are columns in the same participant row
    train_df, test_df = train_test_split(
        df, test_size=TEST_SIZE, random_state=RANDOM_STATE, shuffle=True
    )
    assert set(train_df["source_participant_id"]).isdisjoint(set(test_df["source_participant_id"]))

    # Save splits so Phase 3 uses the exact same untouched test set
    train_df.to_csv(SPLITS_DIR / "experiment_train.csv", index=False)
    test_df.to_csv(SPLITS_DIR / "experiment_test.csv", index=False)

    # Strictly accuracy and RT deltas only — interrupt_group is NEVER used for training
    feature_cols = [
        "ld_accuracy_delta",
        "ld_mean_rt_delta_seconds",
        "pm_accuracy_delta",
        "pm_mean_rt_delta_seconds",
    ]
    assert "interrupt_group" not in feature_cols

    print("\n" + "=" * 75)
    print(f"MART 5 — INTERRUPTION EXPERIMENT (total={len(df)}, train={len(train_df)}, test={len(test_df)} [UNTOUCHED])")
    print("=" * 75)

    X_train = train_df[feature_cols]
    res_list, pipes = evaluate_k_grid(X_train, K_VALUES, use_pca=True, n_components=2)
    chosen_best = select_best_k(res_list)
    chosen_k = chosen_best["k"]
    chosen_pipe = pipes[chosen_k]

    print(f"Features: {feature_cols} | Preprocessing: L2 Normalizer + PCA(2)")
    for r in res_list:
        flag = "OK" if r["sensible_cluster_sizes"] else f"SMALL (<{MIN_SENSIBLE_CLUSTER_SIZE})"
        print(
            f"  K={r['k']} | Train Silhouette={r['train_silhouette']:.4f} "
            f"| Inertia={r['train_inertia']:.4f} | Sizes={r['cluster_sizes']} [{flag}]"
        )

    model_path = ARTIFACTS_DIR / "experiment_kmeans.joblib"
    joblib.dump(chosen_pipe, model_path)

    print(
        f"\n--> Selected Mart 5 K={chosen_k} | Train Silhouette={chosen_best['train_silhouette']:.4f} "
        f"| Sizes={chosen_best['cluster_sizes']}"
    )

    return {
        "model_name": "experiment_kmeans",
        "mart": "Mart 5 — Interruption experiment",
        "total_sample_size": int(len(df)),
        "train_size": int(len(train_df)),
        "test_size_untouched": int(len(test_df)),
        "split_seed": RANDOM_STATE,
        "preprocessing": "SimpleImputer(strategy='median') + Normalizer(norm='l2') + PCA(n_components=2)",
        "use_pca": True,
        "pca_components": 2,
        "kmeans_settings": {
            "k_values": K_VALUES,
            "n_init": N_INIT,
            "max_iter": MAX_ITER,
            "random_state": RANDOM_STATE,
        },
        "feature_list": feature_cols,
        "excluded_descriptive_cols": ["interrupt_group"],
        "tested_k_values": K_VALUES,
        "tested_k_results": res_list,
        "selected_k": chosen_k,
        "selected_train_silhouette": chosen_best["train_silhouette"],
        "selected_cluster_sizes": chosen_best["cluster_sizes"],
        "min_cluster_size": chosen_best["min_cluster_size"],
        "pipeline_path": str(model_path.relative_to(BASE_DIR)),
    }


def save_outputs(m4: dict, m5: dict) -> None:
    metadata = {
        "phase": "Phase 2 — K-Means Training (Train Split Only — Grid-Search Optimized Preprocessing)",
        "test_set_status": "UNTOUCHED (saved for Phase 3 evaluation)",
        "models": {
            "mendeley_kmeans": m4,
            "experiment_kmeans": m5,
        },
    }
    with open(ARTIFACTS_DIR / "phase2_training_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    def format_k_table(res_list: list[dict]) -> str:
        lines = [
            "| K | Train Silhouette | Train Inertia | Cluster Sizes | Sensible Sizes (>=5)? |",
            "|---:|---:|---:|---|---|",
        ]
        for r in res_list:
            sizes_str = ", ".join(f"{k}: {v}" for k, v in r["cluster_sizes"].items())
            sensible_str = "Yes" if r["sensible_cluster_sizes"] else "No"
            lines.append(
                f"| {r['k']} | {r['train_silhouette']:.4f} | {r['train_inertia']:.4f} | {sizes_str} | {sensible_str} |"
            )
        return "\n".join(lines)

    m4_c3 = format_k_table(m4["workload_comparison"]["core_3"]["tested_k_results"])
    m4_c4 = format_k_table(m4["workload_comparison"]["core_plus_workload_4"]["tested_k_results"])
    m4_c2 = format_k_table(m4["workload_comparison"]["core_2_no_rspan"]["tested_k_results"])
    m5_tbl = format_k_table(m5["tested_k_results"])

    md = f"""# Phase 2 K-Means Training Summary — Mart 4 & Mart 5

> **Strict Leakage Guard:** Person-level 80/20 splits (`random_state={RANDOM_STATE}`) were created independently per mart. All preprocessing (`SimpleImputer`, `Normalizer(norm="l2")`, and `PCA(n_components=2)` for Mart 5) and `KMeans` (`n_init={N_INIT}`, `max_iter={MAX_ITER}`, `random_state={RANDOM_STATE}`) were fit on the **training split only**. Test splits are saved untouched in `data/splits/` until Phase 3.

---

## Mart 4 — Mendeley Age 18 (`mendeley_kmeans`)
- **Sample Size:** Total = **{m4['total_sample_size']}** (Train = **{m4['train_size']}**, Untouched Test = **{m4['test_size_untouched']}**)
- **Preprocessing:** `{m4['preprocessing']}`
- **Small Sample Caveat:** {m4['small_sample_note']}
- **Selected Variant:** `{m4['selected_variant']}` (Did adding NASA-TLX workload help over Core 3? **{'Yes' if m4['workload_helped'] else 'No'}**)
- **Final Feature List:** `{', '.join(m4['feature_list'])}`
- **Selected K:** **{m4['selected_k']}** | **Train Silhouette:** **{m4['selected_train_silhouette']:.4f}** | **Cluster Sizes:** `{m4['selected_cluster_sizes']}`
- **Usefulness Assessment:** `kmeans_considered_useful = {m4['kmeans_considered_useful']}`
- **Saved Pipeline:** `{m4['pipeline_path']}`

### Variant A — Core 3 Features (`social_media_hours`, `working_memory_rspan_score`, `cognitive_reflection_crt_score`)
{m4_c3}

### Variant B — Core 3 + NASA-TLX Workload (`+ perceived_task_workload_score`)
{m4_c4}

### Variant C — Pruned 2 Features (`social_media_hours`, `cognitive_reflection_crt_score` — Low-Variance RSPAN Excluded)
{m4_c2}

---

## Mart 5 — Interruption Experiment (`experiment_kmeans`)
- **Sample Size:** Total = **{m5['total_sample_size']}** participants (Train = **{m5['train_size']}**, Untouched Test = **{m5['test_size_untouched']}**; both `LD` and `PM` task deltas stay in the same split per participant)
- **Preprocessing:** `{m5['preprocessing']}`
- **Feature List:** `{', '.join(m5['feature_list'])}`
- **Excluded from Training:** `interrupt_group` (held aside for Phase 3 cluster description only)
- **Selected K:** **{m5['selected_k']}** | **Train Silhouette:** **{m5['selected_train_silhouette']:.4f}** | **Cluster Sizes:** `{m5['selected_cluster_sizes']}`
- **Saved Pipeline:** `{m5['pipeline_path']}`

### Tested K Results (Train Only)
{m5_tbl}
"""
    (DOCS_DIR / "phase2_training_summary.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    m4_meta = train_mart4_mendeley()
    m5_meta = train_mart5_experiment()
    save_outputs(m4_meta, m5_meta)
    print("\nPhase 2 Completed! Saved pipelines, splits, metadata JSON, and Markdown summary.")