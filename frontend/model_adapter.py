"""Read reviewed aggregate model outputs without loading respondent records or joblib."""

import json
from pathlib import Path


MODEL_ROOT = Path(__file__).parents[1] / "backend" / "src" / "model"


class ModelMergeConflict(ValueError):
    """A source artifact has unresolved Git conflict markers."""


def _read(path):
    contents = path.read_text(encoding="utf-8")
    if "<<<<<<< " in contents or ">>>>>>> " in contents:
        raise ModelMergeConflict(f"Unresolved merge markers in {path.name}")
    return json.loads(contents)


def source_runs(mart_key):
    if mart_key in ("youth", "parent"):
        path = MODEL_ROOT / "fl579" / "outputs" / "kmeans_evaluation_report.json"
        preparation = MODEL_ROOT / "fl579" / "outputs" / "feature_prep_report.json"
        briefs = MODEL_ROOT / "fl579" / "outputs" / "llm_cluster_briefs.json"
        report = MODEL_ROOT / "fl579" / "FL579_model_report.md"
        if not all(item.exists() for item in (path, preparation, briefs, report)):
            return []
        result = _read(path)[mart_key]
        brief_items = _read(briefs)[f"{mart_key}_clusters"]
        by_cluster = {int(item["cluster_id"]): item for item in brief_items}
        prepared = _read(preparation)[mart_key]
        features = prepared["feature_columns"]
        if (len(features) != result["num_features"]
                or prepared["final_rows"] != result["rows_clustered"]):
            raise ValueError("FL579 feature preparation and model report disagree")
        profiles = result["cluster_profiles"]
        if sum(int(item["size"]) for item in profiles) != int(result["rows_clustered"]):
            raise ValueError("FL579 cluster sizes do not reconcile with the model row count")
        selected = next((item for item in result["metrics_by_k"] if item["k"] == result["best_k"]), None)
        if not selected or len(profiles) != result["best_k"]:
            raise ValueError("FL579 selected K does not match the reported clusters")
        if (len(by_cluster) != len(profiles) or any(
                int(by_cluster[item["cluster"]]["n_rows"]) != int(item["size"]) for item in profiles)):
            raise ValueError("FL579 cluster briefs and evaluation report disagree")
        return [{
            "mart_key": mart_key,
            "source_view": "gold.v_eb_youth_16_18" if mart_key == "youth" else "gold.v_eb_parent_reported_child_16_18",
            "validation_status": "exploratory",
            "run_id": f"FL579-{mart_key}-K{result['best_k']}-2026-11-28",
            "validation_reference": "backend/src/model/fl579/FL579_model_report.md",
            "features": features,
            "preprocessing": "Continuous fields standardized; encoded categories retained. K selected with 3-fold CV; fitted and profiled on all rows.",
            "metrics": {"rows_clustered": int(result["rows_clustered"]), "selected_k": int(result["best_k"]),
                        "cv_silhouette": selected["cv_silhouette_score"],
                        "in_sample_silhouette": selected["silhouette_score"],
                        "in_sample_davies_bouldin": selected["davies_bouldin_index"]},
            "clusters": [{"id": item["cluster"], "size": int(item["size"]),
                          "profile": {"share_pct": item["share_pct"], **item["means"],
                                      "usage_categories": by_cluster[item["cluster"]]["top_encoded_categories_share"],
                                      "top_outcome_shares": item.get("top_q7_wellbeing_impact_shares",
                                                                  item.get("top_parent_q6_wellbeing_impact_shares", {}))}}
                         for item in profiles],
            "limitations": "Exploratory full-data profiles. No untouched held-out test result is reported for this FL579 run. Outcome categories were compared after clustering, not used as model features.",
        }]

    if mart_key == "ukhls":
        folder = MODEL_ROOT / "UKHLS_ML"
        validation = folder / "validation" / "validation_summary.json"
        training = folder / "Training" / "training_summary.json"
        evaluation = folder / "Testing" / "evaluation_summary.json"
        if not all(path.exists() for path in (validation, training, evaluation)):
            return []
        check, train, test = _read(validation), _read(training), _read(evaluation)
        if (check.get("validation_status") != "usable" or check.get("train_test_overlap") != 0
                or check.get("leaked_forbidden_inputs") or test.get("refitted_on_test") is not False
                or test.get("train_test_person_overlap") != 0
                or train.get("feature_list") != check.get("model_features_in")
                or train.get("selected_k") != test.get("nonempty_clusters_count")):
            raise ValueError("UKHLS validation and evaluation artifacts are inconsistent")
        profiles = train["cluster_profiles_chosen_k"]
        sizes = train["cluster_sizes"][str(train["selected_k"])]
        clusters = []
        for name, profile in profiles.items():
            cluster_id = int(name.rsplit("_", 1)[-1])
            size = int(sizes[str(cluster_id)])
            if size != int(profile["size"]):
                raise ValueError("UKHLS cluster profile and training size disagree")
            clusters.append({"id": cluster_id, "size": size,
                             "profile": {"percentage": profile["percentage"],
                                         "means_original": profile["means_original"],
                                         "medians_original": profile["medians_original"]}})
        if sum(item["size"] for item in clusters) != check["train_rows"]:
            raise ValueError("UKHLS training cluster sizes do not reconcile")
        return [{
            "mart_key": "ukhls", "source_view": "gold.v_ukhls_16_18", "validation_status": "validated",
            "run_id": "UKHLS-wave15-K2-seed42",
            "validation_reference": "backend/src/model/UKHLS_ML/validation/validation_summary.json",
            "features": train["feature_list"],
            "preprocessing": f"Train-only median imputation; {train['scaler_selected']}; seed {train['split_seed']}.",
            "metrics": {"train_rows": check["train_rows"], "test_rows": check["test_rows"],
                        "train_silhouette": check["train_vs_test_comparison"]["train"]["silhouette_score"],
                        "test_silhouette": test["silhouette_score"],
                        "test_davies_bouldin": test["davies_bouldin_score"]},
            "clusters": clusters,
            "limitations": "Profiles and sizes are from training respondents; test metrics are held-out. Only Wave 15 is available. Internet-use frequency is missing/inapplicable for the modeled cohort; it is not social-media hours.",
        }]

    if mart_key in ("memory", "interruption"):
        folder = MODEL_ROOT / "nature_cognitive" / "artifacts"
        training = folder / "phase2_training_metadata.json"
        evaluation = folder / "phase3_test_results.json"
        validation = folder / "phase4_validation_results.json"
        if not all(path.exists() for path in (training, evaluation, validation)):
            return []
        model_name = "mendeley_kmeans" if mart_key == "memory" else "experiment_kmeans"
        validation_key = "mart4_mendeley" if mart_key == "memory" else "mart5_experiment"
        train = _read(training)["models"][model_name]
        test = _read(evaluation)["models"][model_name]
        check = _read(validation)[validation_key]
        decision = check["decision"]
        if decision.startswith("DO NOT USE AS STABLE CLUSTERS"):
            status = "rejected"
        elif decision.startswith("USE (exploratory"):
            status = "exploratory"
        else:
            raise ValueError("Unrecognized Nature validation decision")
        if (train["selected_k"] != test["selected_k"]
                or train["feature_list"] != test["feature_list"]
                or train["feature_list"] != check["audits"]["pipeline_input_features_verified"]):
            raise ValueError("Nature model reports and final validation disagree")
        training_profiles = check["side_by_side"]["train"]["clusters"]
        if sum(int(item["count"]) for item in training_profiles) != int(train["train_size"]):
            raise ValueError("Nature training cluster sizes do not reconcile")
        clusters = [{"id": int(item["cluster_id"]), "size": int(item["count"]),
                     "profile": {"share_pct": item["pct"],
                                 "means_original": {key: value["mean"] for key, value in item["stats"].items()},
                                 "medians_original": {key: value["median"] for key, value in item["stats"].items()}}}
                    for item in training_profiles]
        metrics = {"train_rows": train["train_size"], "test_rows": test["test_count"],
                   "selected_k": train["selected_k"],
                   "train_silhouette": check["side_by_side"]["train"]["silhouette"],
                   "test_silhouette": check["side_by_side"]["test"]["silhouette"],
                   "test_nonempty_clusters": check["side_by_side"]["test"]["nonempty_clusters"]}
        return [{
            "mart_key": mart_key,
            "source_view": ("gold.v_nature_mendeley_memory_task_mart" if mart_key == "memory"
                            else "gold.v_nature_interruption_paired"),
            "validation_status": status,
            "run_id": f"Nature-{model_name}-K{train['selected_k']}-seed42",
            "validation_reference": "backend/src/model/nature_cognitive/artifacts/phase4_validation_results.json",
            "features": train["feature_list"],
            "preprocessing": (f"Participant-level train/test split; {train['preprocessing']}. "
                              "Fitted on training rows only; profiles below describe training rows."),
            "metrics": metrics,
            "clusters": clusters,
            "limitations": check["decision_reason"],
        }]

    return []
