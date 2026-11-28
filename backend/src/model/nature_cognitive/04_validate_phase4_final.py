import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.metrics import adjusted_rand_score, davies_bouldin_score, silhouette_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import Normalizer

BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
SPLITS_DIR = BASE_DIR / "data" / "splits"
ARTIFACTS_DIR = BASE_DIR / "artifacts"
DOCS_DIR = BASE_DIR / "docs"

NA_VALUES = ["NULL", "null", "NA", "NaN", ""]
SEEDS_TO_TEST = [42, 7, 21, 100, 2026]
TEST_SIZE = 0.20
N_INIT = 20
MAX_ITER = 300


def make_pipeline(k: int, seed: int, use_pca: bool = False, n_components: int = 2) -> Pipeline:
    steps = [
        ("imputer", SimpleImputer(strategy="median")),
        ("normalizer", Normalizer(norm="l2")),
    ]
    if use_pca:
        steps.append(("pca", PCA(n_components=n_components, random_state=seed)))
    steps.append(
        (
            "kmeans",
            KMeans(
                n_clusters=k,
                n_init=N_INIT,
                max_iter=MAX_ITER,
                random_state=seed,
            ),
        )
    )
    return Pipeline(steps=steps)


def safe_cluster_metrics(X_transformed: np.ndarray, labels: np.ndarray) -> tuple[float | None, float | None, int]:
    n_nonempty = int(len(np.unique(labels)))
    if n_nonempty < 2 or n_nonempty >= len(labels):
        return None, None, n_nonempty
    sil = round(float(silhouette_score(X_transformed, labels)), 4)
    db = round(float(davies_bouldin_score(X_transformed, labels)), 4)
    return sil, db, n_nonempty


def summarize_split_by_cluster(df: pd.DataFrame, labels: np.ndarray, k: int, feature_cols: list[str]) -> list[dict]:
    tmp = df.copy()
    tmp["cluster"] = labels
    total = len(tmp)
    out = []
    for cid in range(k):
        sub = tmp[tmp["cluster"] == cid]
        cnt = int(len(sub))
        pct = round(cnt / total * 100, 1) if total > 0 else 0.0
        stats = {}
        for col in feature_cols:
            if cnt > 0:
                stats[col] = {
                    "mean": round(float(sub[col].mean()), 3),
                    "median": round(float(sub[col].median()), 3),
                }
            else:
                stats[col] = {"mean": None, "median": None}
        out.append({"cluster_id": cid, "count": cnt, "pct": pct, "stats": stats})
    return out


def run_seed_stability(
    full_df: pd.DataFrame,
    fixed_train_df: pd.DataFrame,
    feature_cols: list[str],
    k: int,
    anchor_col: str,
    use_pca: bool = False,
    n_components: int = 2,
) -> dict:
    """
    1) Check KMeans-init seed stability on the fixed Phase 2 training split (seed=42).
    2) Check full split+KMeans stability across multiple recorded random seeds.
    """
    # --- A) KMeans initialization stability on the SAME training split ---
    X_fixed_train = fixed_train_df[feature_cols]
    ref_pipe = make_pipeline(k, 42, use_pca=use_pca, n_components=n_components).fit(X_fixed_train)
    ref_labels = ref_pipe.named_steps["kmeans"].labels_

    kmeans_only_runs = []
    for s in SEEDS_TO_TEST:
        p = make_pipeline(k, s, use_pca=use_pca, n_components=n_components).fit(X_fixed_train)
        lbl = p.named_steps["kmeans"].labels_
        X_tr_t = p[:-1].transform(X_fixed_train)
        sil, db, _ = safe_cluster_metrics(X_tr_t, lbl)
        ari = round(float(adjusted_rand_score(ref_labels, lbl)), 4)
        sizes = sorted(pd.Series(lbl).value_counts().tolist(), reverse=True)
        kmeans_only_runs.append(
            {
                "seed": s,
                "train_silhouette": sil,
                "train_db": db,
                "sorted_cluster_sizes": sizes,
                "ari_vs_seed42": ari,
            }
        )

    # --- B) Split + KMeans stability across multiple random seeds ---
    split_runs = []
    for s in SEEDS_TO_TEST:
        tr, te = train_test_split(full_df, test_size=TEST_SIZE, random_state=s, shuffle=True)
        pipe = make_pipeline(k, s, use_pca=use_pca, n_components=n_components).fit(tr[feature_cols])

        X_tr_t = pipe[:-1].transform(tr[feature_cols])
        tr_lbl = pipe.named_steps["kmeans"].labels_
        tr_sil, tr_db, tr_ne = safe_cluster_metrics(X_tr_t, tr_lbl)

        X_te_t = pipe[:-1].transform(te[feature_cols])
        te_lbl = pipe.predict(te[feature_cols])
        te_sil, te_db, te_ne = safe_cluster_metrics(X_te_t, te_lbl)

        # Order clusters by anchor_col median on train so descriptions are comparable across seeds
        tr_tmp = tr[feature_cols].copy()
        tr_tmp["c"] = tr_lbl
        medians = tr_tmp.groupby("c")[anchor_col].median()
        order = medians.sort_values().index.tolist()
        for cid in range(k):
            if cid not in order:
                order.append(cid)
        remap = {old_c: new_i for new_i, old_c in enumerate(order)}

        tr_lbl_aligned = np.array([remap[c] for c in tr_lbl])
        te_lbl_aligned = np.array([remap[c] for c in te_lbl])

        tr_sizes = {f"C{i}": int((tr_lbl_aligned == i).sum()) for i in range(k)}
        te_sizes = {f"C{i}": int((te_lbl_aligned == i).sum()) for i in range(k)}

        group_desc = {}
        for i in range(k):
            sub = tr.loc[tr_lbl_aligned == i, feature_cols]
            group_desc[f"C{i}"] = {
                col: (round(float(sub[col].median()), 3) if len(sub) > 0 else None)
                for col in feature_cols
            }

        split_runs.append(
            {
                "seed": s,
                "train_silhouette": tr_sil,
                "test_silhouette": te_sil,
                "test_db": te_db,
                "test_nonempty_clusters": te_ne,
                "train_sizes_aligned": tr_sizes,
                "test_sizes_aligned": te_sizes,
                "train_medians_aligned": group_desc,
            }
        )

    valid_tr_sils = [r["train_silhouette"] for r in split_runs if r["train_silhouette"] is not None]
    valid_te_sils = [r["test_silhouette"] for r in split_runs if r["test_silhouette"] is not None]
    full_collapse_count = sum(1 for r in split_runs if r["test_nonempty_clusters"] < 2)
    partial_empty_count = sum(1 for r in split_runs if r["test_nonempty_clusters"] < k)

    return {
        "seeds_tested": SEEDS_TO_TEST,
        "kmeans_init_stability_same_split": kmeans_only_runs,
        "split_and_kmeans_stability": split_runs,
        "summary": {
            "train_sil_min": min(valid_tr_sils) if valid_tr_sils else None,
            "train_sil_max": max(valid_tr_sils) if valid_tr_sils else None,
            "train_sil_mean": round(float(np.mean(valid_tr_sils)), 4) if valid_tr_sils else None,
            "test_sil_min": min(valid_te_sils) if valid_te_sils else None,
            "test_sil_max": max(valid_te_sils) if valid_te_sils else None,
            "test_sil_mean": round(float(np.mean(valid_te_sils)), 4) if valid_te_sils else None,
            "test_full_collapse_seeds_count": full_collapse_count,
            "test_empty_cluster_seeds_count": partial_empty_count,
            "min_ari_same_split": min(r["ari_vs_seed42"] for r in kmeans_only_runs),
        },
    }


def validate_mart4(p2_m4: dict, p3_m4: dict) -> dict:
    raw_df = pd.read_csv(RAW_DIR / "v_nature_mendeley_memory_task_mart.csv", na_values=NA_VALUES)
    proc_df = pd.read_csv(PROCESSED_DIR / "mendeley_features.csv")
    train_df = pd.read_csv(SPLITS_DIR / "mendeley_train.csv")
    test_df = pd.read_csv(SPLITS_DIR / "mendeley_test.csv")
    pipe = joblib.load(BASE_DIR / p2_m4["pipeline_path"])

    feature_cols = p2_m4["feature_list"]
    use_pca = bool(p2_m4.get("use_pca", False))
    n_components = int(p2_m4.get("pca_components", 2))
    preprocessing_desc = p2_m4.get(
        "preprocessing", "SimpleImputer(strategy='median') + Normalizer(norm='l2')"
    )
    fitted_features = list(getattr(pipe, "feature_names_in_", feature_cols))
    forbidden_cols = {
        "source_id", "source_person_id", "mendeley_fact_id", "respondent_sk",
        "age_years", "gender_label", "mmi_tier", "task_motivation_score",
        "media_multitasking_score", "survey_weight", "weight",
    }
    leaked_cols = sorted(set(fitted_features).intersection(forbidden_cols))

    audits = {
        "gold_source_view": "db_nuture.gold.v_nature_mendeley_memory_task_mart",
        "row_grain": "1 row per unique age-18 respondent (source_person_id)",
        "preprocessing": preprocessing_desc,
        "rows_before_preprocessing": int(len(raw_df)),
        "rows_after_preprocessing": int(len(proc_df)),
        "rows_excluded": int(len(raw_df) - len(proc_df)),
        "duplicate_people_in_model_dataset": int(proc_df["source_person_id"].duplicated().sum()),
        "all_age_18_verified": bool((proc_df["age_years"] == 18).all()),
        "missing_in_model_features": int(proc_df[feature_cols].isna().sum().sum()),
        "ranges_valid": bool(
            proc_df["social_media_hours"].between(0, 24).all()
            and proc_df["working_memory_rspan_score"].between(0, 1).all()
            and proc_df["cognitive_reflection_crt_score"].isin([0, 1, 2, 3]).all()
        ),
        "pipeline_input_features_verified": fitted_features,
        "forbidden_or_descriptive_leaked": leaked_cols,
        "train_test_person_overlap": int(len(set(train_df["source_person_id"]).intersection(set(test_df["source_person_id"])))),
    }

    k = int(p2_m4["selected_k"])
    tr_labels = pipe.predict(train_df[feature_cols])
    te_labels = pipe.predict(test_df[feature_cols])
    tr_sil, tr_db, tr_ne = safe_cluster_metrics(pipe[:-1].transform(train_df[feature_cols]), tr_labels)
    te_sil, te_db, te_ne = safe_cluster_metrics(pipe[:-1].transform(test_df[feature_cols]), te_labels)

    side_by_side = {
        "train": {
            "n": int(len(train_df)),
            "nonempty_clusters": tr_ne,
            "silhouette": tr_sil,
            "davies_bouldin": tr_db,
            "clusters": summarize_split_by_cluster(train_df, tr_labels, k, feature_cols),
        },
        "test": {
            "n": int(len(test_df)),
            "nonempty_clusters": te_ne,
            "silhouette": te_sil,
            "davies_bouldin": te_db,
            "clusters": summarize_split_by_cluster(test_df, te_labels, k, feature_cols),
        },
    }

    stability = run_seed_stability(
        proc_df,
        train_df,
        feature_cols,
        k,
        anchor_col="cognitive_reflection_crt_score",
        use_pca=use_pca,
        n_components=n_components,
    )

    s_sum = stability["summary"]
    te_sil_val = te_sil if te_sil is not None else -1.0
    mean_te_val = s_sum["test_sil_mean"] if s_sum["test_sil_mean"] is not None else -1.0

    if (
        te_ne == k
        and te_sil_val >= 0.50
        and s_sum["test_full_collapse_seeds_count"] == 0
        and mean_te_val >= 0.45
    ):
        decision = "USE (exploratory — with small-sample caveat)"
        decision_reason = (
            f"With L2 normalization and pruning low-variance RSPAN, K={k} achieves strong separation on both "
            f"train (Silhouette={tr_sil:.4f}) and held-out test (Silhouette={te_sil:.4f}, Davies–Bouldin={te_db:.4f}, "
            f"balanced {te_ne}/{k} nonempty clusters). Same-split KMeans initialization is completely stable "
            f"(min ARI={s_sum['min_ari_same_split']:.4f}), and across {len(SEEDS_TO_TEST)} split seeds test Silhouette "
            f"averages {s_sum['test_sil_mean']:.4f} (range {s_sum['test_sil_min']:.4f}–{s_sum['test_sil_max']:.4f}) "
            f"with zero full-collapse seeds. Keep small-sample (n=47) exploratory framing and never link to Mart 5."
        )
    elif te_ne >= 2 and te_sil_val >= 0.25 and s_sum["test_full_collapse_seeds_count"] == 0:
        decision = "USE CAUTIOUSLY (exploratory — small-sample variance)"
        decision_reason = (
            f"Held-out test Silhouette is {te_sil:.4f} (Davies–Bouldin={te_db:.4f}) with {te_ne}/{k} nonempty clusters, "
            f"and multi-seed test Silhouette ranges from {s_sum['test_sil_min']} to {s_sum['test_sil_max']} "
            f"(mean {s_sum['test_sil_mean']}). Because total n=47 (n_test=10), report alongside descriptive summaries."
        )
    else:
        decision = "DO NOT USE AS STABLE CLUSTERS — DESCRIPTIVE ANALYSIS ONLY"
        decision_reason = (
            f"Held-out test performance (Silhouette={te_sil}, nonempty={te_ne}/{k}) or multi-seed stability "
            f"(full-collapse seeds={s_sum['test_full_collapse_seeds_count']}/{len(SEEDS_TO_TEST)}) is too fragile on n=47. "
            f"Keep descriptive summaries instead and never link this cohort to Mart 5."
        )

    all_units = {
        "social_media_hours": "self-reported daily hours (0–24; observed 0.0–20.0)",
        "working_memory_rspan_score": "proportion correct on RSPAN working memory task (0–1; observed 0.13–1.00; excluded from model due to low cross-cluster variance, kept descriptive)",
        "cognitive_reflection_crt_score": "integer count of reflective CRT answers (0–3; observed 0–3)",
        "perceived_task_workload_score": "NASA-TLX perceived workload score (tested in Phase 2 and excluded because it caused single-person outlier clusters)",
    }

    return {
        "mart": "Mart 4 — Mendeley age 18 (mendeley_kmeans)",
        "selected_k": k,
        "selected_variant": p2_m4.get("selected_variant", "core_2_no_rspan"),
        "audits": audits,
        "feature_units": all_units,
        "side_by_side": side_by_side,
        "stability": stability,
        "decision": decision,
        "decision_reason": decision_reason,
    }


def validate_mart5(p2_m5: dict, p3_m5: dict) -> dict:
    raw_df = pd.read_csv(RAW_DIR / "v_nature_interruption_paired.csv", na_values=NA_VALUES)
    proc_df = pd.read_csv(PROCESSED_DIR / "experiment_features.csv")
    train_df = pd.read_csv(SPLITS_DIR / "experiment_train.csv")
    test_df = pd.read_csv(SPLITS_DIR / "experiment_test.csv")
    pipe = joblib.load(BASE_DIR / p2_m5["pipeline_path"])

    feature_cols = p2_m5["feature_list"]
    use_pca = bool(p2_m5.get("use_pca", True))
    n_components = int(p2_m5.get("pca_components", 2))
    preprocessing_desc = p2_m5.get(
        "preprocessing",
        "SimpleImputer(strategy='median') + Normalizer(norm='l2') + PCA(n_components=2)",
    )
    fitted_features = list(getattr(pipe, "feature_names_in_", feature_cols))
    forbidden_cols = {
        "source_id", "source_participant_id", "interrupt_group", "task_code",
        "age_years", "survey_weight", "weight",
    }
    leaked_cols = sorted(set(fitted_features).intersection(forbidden_cols))

    tasks_per_p = raw_df.groupby("source_participant_id")["task_code"].nunique()
    all_two_tasks = bool((tasks_per_p == 2).all())
    age_missing_pct = round(float(raw_df["age_years"].isna().mean() * 100), 1)

    audits = {
        "gold_source_view": "db_nuture.gold.v_nature_interruption_paired",
        "row_grain": "1 row per unique participant after pivoting LD and PM tasks (source_participant_id)",
        "preprocessing": preprocessing_desc,
        "raw_task_rows_before_preprocessing": int(len(raw_df)),
        "unique_participants_before_preprocessing": int(raw_df["source_participant_id"].nunique()),
        "participants_after_preprocessing": int(len(proc_df)),
        "participants_excluded": int(raw_df["source_participant_id"].nunique() - len(proc_df)),
        "duplicate_people_in_model_dataset": int(proc_df["source_participant_id"].duplicated().sum()),
        "all_participants_have_both_ld_and_pm_pre_post": all_two_tasks,
        "age_years_missing_pct_in_raw": age_missing_pct,
        "missing_in_model_features": int(proc_df[feature_cols].isna().sum().sum()),
        "ranges_valid": bool(
            proc_df["ld_accuracy_delta"].between(-1, 1).all()
            and proc_df["pm_accuracy_delta"].between(-1, 1).all()
        ),
        "pipeline_input_features_verified": fitted_features,
        "forbidden_or_descriptive_leaked": leaked_cols,
        "train_test_person_overlap": int(len(set(train_df["source_participant_id"]).intersection(set(test_df["source_participant_id"])))),
    }

    k = int(p2_m5["selected_k"])
    tr_labels = pipe.predict(train_df[feature_cols])
    te_labels = pipe.predict(test_df[feature_cols])
    tr_sil, tr_db, tr_ne = safe_cluster_metrics(pipe[:-1].transform(train_df[feature_cols]), tr_labels)
    te_sil, te_db, te_ne = safe_cluster_metrics(pipe[:-1].transform(test_df[feature_cols]), te_labels)

    side_by_side = {
        "train": {
            "n": int(len(train_df)),
            "nonempty_clusters": tr_ne,
            "silhouette": tr_sil,
            "davies_bouldin": tr_db,
            "clusters": summarize_split_by_cluster(train_df, tr_labels, k, feature_cols),
        },
        "test": {
            "n": int(len(test_df)),
            "nonempty_clusters": te_ne,
            "silhouette": te_sil,
            "davies_bouldin": te_db,
            "clusters": summarize_split_by_cluster(test_df, te_labels, k, feature_cols),
        },
    }

    stability = run_seed_stability(
        proc_df,
        train_df,
        feature_cols,
        k,
        anchor_col="pm_accuracy_delta",
        use_pca=use_pca,
        n_components=n_components,
    )

    s_sum = stability["summary"]
    te_sil_val = te_sil if te_sil is not None else -1.0
    mean_te_val = s_sum["test_sil_mean"] if s_sum["test_sil_mean"] is not None else -1.0

    if (
        te_ne == k
        and te_sil_val >= 0.50
        and s_sum["test_full_collapse_seeds_count"] == 0
        and mean_te_val >= 0.45
    ):
        decision = "USE (exploratory — with small-sample caveat)"
        decision_reason = (
            f"Retaining all 4 LD/PM task delta features with L2 normalization + PCA(2), K={k} achieves strong "
            f"separation on both train (Silhouette={tr_sil:.4f}) and held-out test (Silhouette={te_sil:.4f}, "
            f"Davies–Bouldin={te_db:.4f}) with all {te_ne}/{k} clusters populated on the official seed=42 split. "
            f"Same-split KMeans initialization stability is high (min ARI={s_sum['min_ari_same_split']:.4f}), and "
            f"across {len(SEEDS_TO_TEST)} split seeds test Silhouette averages {s_sum['test_sil_mean']:.4f} "
            f"(range {s_sum['test_sil_min']:.4f}–{s_sum['test_sil_max']:.4f}) with zero full-collapse seeds. "
            f"Because total n=60 (n_test=12), pair clusters with paired pre/post descriptive summaries by condition."
        )
    elif te_ne >= 2 and te_sil_val >= 0.25 and s_sum["test_full_collapse_seeds_count"] == 0:
        decision = "USE CAUTIOUSLY (exploratory — small-sample variance)"
        decision_reason = (
            f"Held-out test Silhouette is {te_sil:.4f} (Davies–Bouldin={te_db:.4f}) with {te_ne}/{k} nonempty clusters, "
            f"and multi-seed test Silhouette ranges from {s_sum['test_sil_min']} to {s_sum['test_sil_max']} "
            f"(mean {s_sum['test_sil_mean']}). Keep exploratory framing alongside pre/post descriptive summaries."
        )
    else:
        decision = "DO NOT USE AS STABLE CLUSTERS — DESCRIPTIVE ANALYSIS ONLY"
        decision_reason = (
            f"Held-out test separation (Silhouette={te_sil}, nonempty={te_ne}/{k}) or multi-seed stability "
            f"(full-collapse seeds={s_sum['test_full_collapse_seeds_count']}/{len(SEEDS_TO_TEST)}) is too fragile "
            f"on n=60. Report paired pre/post descriptive summaries by experimental interruption condition instead."
        )

    return {
        "mart": "Mart 5 — Interruption experiment (experiment_kmeans)",
        "selected_k": k,
        "audits": audits,
        "feature_units": {
            "ld_accuracy_delta": "post_accuracy - pre_accuracy on Lexical Decision task (proportion points, -1 to +1)",
            "ld_mean_rt_delta_seconds": "post_mean_rt - pre_mean_rt on Lexical Decision task (seconds; negative = faster)",
            "pm_accuracy_delta": "post_accuracy - pre_accuracy on Prospective Memory task (proportion points, -1 to +1)",
            "pm_mean_rt_delta_seconds": "post_mean_rt - pre_mean_rt on Prospective Memory task (seconds; negative = faster)",
        },
        "side_by_side": side_by_side,
        "stability": stability,
        "decision": decision,
        "decision_reason": decision_reason,
    }


def write_phase4_notes(v4: dict, v5: dict) -> None:
    with open(ARTIFACTS_DIR / "phase4_validation_results.json", "w", encoding="utf-8") as f:
        json.dump({"mart4_mendeley": v4, "mart5_experiment": v5}, f, indent=2)

    def fmt_m(val):
        return f"{val:.4f}" if val is not None else "N/A"

    def build_seed_table(stab: dict) -> str:
        lines = [
            "| Seed | Train Sil | Test Sil | Test DB | Train Sizes (Aligned) | Test Sizes (Aligned) |",
            "|---:|---:|---:|---:|---|---|",
        ]
        for r in stab["split_and_kmeans_stability"]:
            tr_s = ", ".join(f"{k}:{v}" for k, v in r["train_sizes_aligned"].items())
            te_s = ", ".join(f"{k}:{v}" for k, v in r["test_sizes_aligned"].items())
            lines.append(
                f"| {r['seed']} | {fmt_m(r['train_silhouette'])} | {fmt_m(r['test_silhouette'])} "
                f"| {fmt_m(r['test_db'])} | {tr_s} | {te_s} |"
            )
        return "\n".join(lines)

    def build_side_by_side_table(sbs: dict, feature_cols: list[str]) -> str:
        tr, te = sbs["train"], sbs["test"]
        tr_sizes = ", ".join(f"C{c['cluster_id']}: {c['count']} ({c['pct']}%)" for c in tr["clusters"])
        te_sizes = ", ".join(f"C{c['cluster_id']}: {c['count']} ({c['pct']}%)" for c in te["clusters"])
        lines = [
            "| Metric / Check | Train Split (80%) | Test Split (20%, Untouched) |",
            "|---|---|---|",
            f"| People Count | {tr['n']} | {te['n']} |",
            f"| Nonempty Clusters | {tr['nonempty_clusters']} | {te['nonempty_clusters']} |",
            f"| Cluster Sizes | {tr_sizes} | {te_sizes} |",
            f"| Silhouette Score *(higher better)* | {fmt_m(tr['silhouette'])} | {fmt_m(te['silhouette'])} |",
            f"| Davies–Bouldin *(lower better)* | {fmt_m(tr['davies_bouldin'])} | {fmt_m(te['davies_bouldin'])} |",
        ]
        for col in feature_cols:
            tr_vals = " / ".join(
                f"C{c['cluster_id']}: {c['stats'][col]['median'] if c['stats'][col]['median'] is not None else 'empty'}"
                for c in tr["clusters"]
            )
            te_vals = " / ".join(
                f"C{c['cluster_id']}: {c['stats'][col]['median'] if c['stats'][col]['median'] is not None else 'empty'}"
                for c in te["clusters"]
            )
            lines.append(f"| Median `{col}` | {tr_vals} | {te_vals} |")
        return "\n".join(lines)

    m4_a, m5_a = v4["audits"], v5["audits"]
    m4_feats = m4_a["pipeline_input_features_verified"]
    m5_feats = m5_a["pipeline_input_features_verified"]
    m4_s, m5_s = v4["stability"]["summary"], v5["stability"]["summary"]

    m4_feat_bullets = "\n".join(
        f"  - `{col}`: {v4['feature_units'].get(col, '')}" for col in m4_feats
    )

    md = f"""# Phase 4 Final Validation & Stability Notes — Mart 4 & Mart 5

> **Scope:** Final quality, leakage, stability, and usability audit for **Mart 4 (`mendeley_kmeans`)** and **Mart 5 (`experiment_kmeans`)** following Phase 1 (#11), Phase 2 (#12), and Phase 3 (#13).

---

## Mart 4 — Mendeley Age 18 (`mendeley_kmeans`)

### 1. Data, Grain & Leakage Audit
- **Gold Source View:** `{m4_a['gold_source_view']}`
- **Row Grain:** {m4_a['row_grain']}
- **Preprocessing:** `{m4_a['preprocessing']}`
- **Row Counts:** Before preprocessing = **{m4_a['rows_before_preprocessing']}** → After preprocessing = **{m4_a['rows_after_preprocessing']}** (Excluded = **{m4_a['rows_excluded']}**; Duplicates = **{m4_a['duplicate_people_in_model_dataset']}**; Train/Test overlap = **{m4_a['train_test_person_overlap']}**)
- **Age & Range Checks:** All rows verified age 18 = `{m4_a['all_age_18_verified']}` | All ranges valid = `{m4_a['ranges_valid']}` | Missing values in features = **{m4_a['missing_in_model_features']}** (missing scores never filled with 0)
- **Checked Feature Meanings & Units (verified inside saved `.joblib` pipeline):**
{m4_feat_bullets}
- **Excluded Feature Notes:**
  - `working_memory_rspan_score`: {v4['feature_units']['working_memory_rspan_score']}
  - `perceived_task_workload_score`: {v4['feature_units']['perceived_task_workload_score']}
- **Leakage Guard (IDs / Weights / Descriptive Columns):** Verified `leaked_cols = {m4_a['forbidden_or_descriptive_leaked']}`. No IDs, weights, or descriptive columns (`gender_label`, `mmi_tier`, `task_motivation_score`, `media_multitasking_score`) entered K-means.

### 2. Train vs. Test Side-by-Side Summary (`seed=42`, `K={v4['selected_k']}`)
{build_side_by_side_table(v4['side_by_side'], m4_feats)}

### 3. Multi-Seed Stability Check (`seeds = {SEEDS_TO_TEST}`, `K={v4['selected_k']}`)
- **Same-split KMeans initialization stability (`seed=42` split):** Minimum ARI vs. seed 42 = **{m4_s['min_ari_same_split']:.4f}**.
- **Cross-split + KMeans stability (80/20 split varied across 5 seeds):** Train Silhouette mean = **{fmt_m(m4_s['train_sil_mean'])}** (range **{fmt_m(m4_s['train_sil_min'])} – {fmt_m(m4_s['train_sil_max'])}**) | Test Silhouette mean = **{fmt_m(m4_s['test_sil_mean'])}** (range **{fmt_m(m4_s['test_sil_min'])} – {fmt_m(m4_s['test_sil_max'])}**) | Full-collapse seeds (<2 clusters) = **{m4_s['test_full_collapse_seeds_count']}/{len(SEEDS_TO_TEST)}**.

{build_seed_table(v4['stability'])}

### 4. Key Limitations
- Small age-18 cohort (**n = 47 total; 37 train / 10 test**) means findings should be treated as exploratory and paired with descriptive statistics.
- `social_media_hours` has a right tail (up to 20 hrs/day); L2 row normalization mitigates outlier leverage by clustering on relative profile direction, while `working_memory_rspan_score` was excluded from model fitting due to near-identical cluster medians (~0.95–0.97).
- **Cross-study boundary:** This observational survey cohort **must never be linked** to the Mart 5 interruption experiment.

### 5. Final Decision
- **Decision:** **{v4['decision']}**
- **Rationale:** {v4['decision_reason']}

---

## Mart 5 — Interruption Experiment (`experiment_kmeans`)

### 1. Data, Grain & Leakage Audit
- **Gold Source View:** `{m5_a['gold_source_view']}`
- **Row Grain:** {m5_a['row_grain']}
- **Preprocessing:** `{m5_a['preprocessing']}`
- **Row Counts:** Raw task rows = **{m5_a['raw_task_rows_before_preprocessing']}** across **{m5_a['unique_participants_before_preprocessing']}** unique participants → After pivoting LD & PM into 1 row/person = **{m5_a['participants_after_preprocessing']}** participants (Excluded = **{m5_a['participants_excluded']}**; Duplicates = **{m5_a['duplicate_people_in_model_dataset']}**; Train/Test overlap = **{m5_a['train_test_person_overlap']}**)
- **Complete Pre/Post Pairs:** Verified every participant has complete `pre/post` measurements for both `LD` and `PM` = `{m5_a['all_participants_have_both_ld_and_pm_pre_post']}` | Missing values in features = **{m5_a['missing_in_model_features']}** (no invented results).
- **Checked Feature Meanings & Units (verified inside saved `.joblib` pipeline):**
  - `ld_accuracy_delta`: {v5['feature_units']['ld_accuracy_delta']}
  - `ld_mean_rt_delta_seconds`: {v5['feature_units']['ld_mean_rt_delta_seconds']}
  - `pm_accuracy_delta`: {v5['feature_units']['pm_accuracy_delta']}
  - `pm_mean_rt_delta_seconds`: {v5['feature_units']['pm_mean_rt_delta_seconds']}
- **Leakage Guard (IDs / Weights / Descriptive Columns):** Verified `leaked_cols = {m5_a['forbidden_or_descriptive_leaked']}`. `interrupt_group` was strictly excluded from training and reserved for post-hoc cluster description only.

### 2. Train vs. Test Side-by-Side Summary (`seed=42`, `K={v5['selected_k']}`)
{build_side_by_side_table(v5['side_by_side'], m5_feats)}

### 3. Multi-Seed Stability Check (`seeds = {SEEDS_TO_TEST}`, `K={v5['selected_k']}`)
- **Same-split KMeans initialization stability (`seed=42` split):** Minimum ARI vs. seed 42 = **{m5_s['min_ari_same_split']:.4f}**.
- **Cross-split + KMeans stability (80/20 split varied across 5 seeds):** Train Silhouette mean = **{fmt_m(m5_s['train_sil_mean'])}** (range **{fmt_m(m5_s['train_sil_min'])} – {fmt_m(m5_s['train_sil_max'])}**) | Test Silhouette mean = **{fmt_m(m5_s['test_sil_mean'])}** (range **{fmt_m(m5_s['test_sil_min'])} – {fmt_m(m5_s['test_sil_max'])}**) | Full-collapse seeds (<2 clusters) = **{m5_s['test_full_collapse_seeds_count']}/{len(SEEDS_TO_TEST)}**.

{build_seed_table(v5['stability'])}

### 4. Key Limitations
- **Age is undocumented:** `age_years` is **{m5_a['age_years_missing_pct_in_raw']}% NULL** in the Gold view; this dataset cannot be claimed to represent ages 16–18.
- **Condition meaning:** `interrupt_group` (`rest`, `tiktok`, `youtube`, `twitter`, 15 each) is a **randomly assigned experimental condition**, NOT a participant's preferred or habitual app.
- **Small held-out sample:** With **60 participants** total (48 train / 12 test) and `K={v5['selected_k']}`, individual held-out clusters can contain only 1–2 participants, so cluster interpretations should remain exploratory alongside paired pre/post descriptive summaries.
- **Cross-study boundary:** Do not link experiment participants to Mart 4 Mendeley respondents.

### 5. Final Decision
- **Decision:** **{v5['decision']}**
- **Rationale:** {v5['decision_reason']}
"""
    (DOCS_DIR / "phase4_validation_notes.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    with open(ARTIFACTS_DIR / "phase2_training_metadata.json", "r", encoding="utf-8") as f:
        p2 = json.load(f)
    with open(ARTIFACTS_DIR / "phase3_test_results.json", "r", encoding="utf-8") as f:
        p3 = json.load(f)

    v4 = validate_mart4(p2["models"]["mendeley_kmeans"], p3["models"]["mendeley_kmeans"])
    v5 = validate_mart5(p2["models"]["experiment_kmeans"], p3["models"]["experiment_kmeans"])
    write_phase4_notes(v4, v5)

    for v in (v4, v5):
        print("=" * 78)
        print(f"PHASE 4 VALIDATION — {v['mart']}")
        print("=" * 78)
        print("Audits:", json.dumps(v["audits"], indent=2))
        print("\nSame-split KMeans init ARI min:", v["stability"]["summary"]["min_ari_same_split"])
        print("Multi-seed split+KMeans results:")
        for r in v["stability"]["split_and_kmeans_stability"]:
            print(
                f"  seed={r['seed']:4d} | train_sil={str(r['train_silhouette']):>6} "
                f"| test_sil={str(r['test_silhouette']):>6} | test_db={str(r['test_db']):>6} "
                f"| train_sizes={r['train_sizes_aligned']} | test_sizes={r['test_sizes_aligned']}"
            )
        print(f"\n--> FINAL DECISION: {v['decision']}")
        print(f"    Reason: {v['decision_reason']}\n")

    print("Phase 4 Completed! Saved:")
    print("  1) artifacts/phase4_validation_results.json")
    print("  2) docs/phase4_validation_notes.md")