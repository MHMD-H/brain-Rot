"""Build the single reviewable V1 report from completed local run audits."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
MODEL = ROOT / "backend/src/model/final_mart_prediction"
CLUSTER = ROOT / "backend/src/model/youth_clustering/output/final_v1/report.json"
AUDIT = MODEL / "testing_evaluation/final_run/run_audit.json"
REPORT = ROOT / "docs/FINAL_ANALYSIS.md"


def pct(value):
    return f"{value * 100:.2f}%"


def build():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    cluster = json.loads(CLUSTER.read_text(encoding="utf-8"))
    if audit["input_sha256"] != cluster["source_sha256"]:
        raise ValueError("Supervised and cluster audits refer to different inputs")
    if audit["selection_metric"] != "accuracy" or len(audit["experiments"]) != 6:
        raise ValueError("Final run requires six experiments selected by accuracy")
    lines = [
        "# Final mart V1 — unified EDA and ML report", "",
        "## Source and question", "",
        "**Question:** Do youth responses about perceived social-media impact (FL579 Q7) differ in predictive performance when Priority 2 youth and matched source-group summaries are added to the baseline? This is prediction and association, not causation or clinical diagnosis.", "",
        f"- Local export: `{Path(audit['input_path']).name}`; SHA-256: `{audit['input_sha256']}`. The supervised and clustering runs used the same file. Live SQL Server reconciliation has **not** been performed.",
        f"- Headerless V1 export: **55 columns**, {audit['source_audit']['source_rows']:,} scenario rows and {audit['source_audit']['unique_youth']:,} distinct FL579 youths (ages 16–18). The grain is one integrated youth × matching scenario row, not one person per row.",
        f"- Repeated youths in the source: {audit['source_audit']['repeated_youth']:,}; maximum rows per youth: {audit['source_audit']['max_rows_per_youth']}. Independent datasets have no verified shared person identifier: matched summaries must not be described as observations on the same youth.", "",
        "### Source audit", "",
        "| Check | Value |", "|---|---:|",
        *[f"| Missing `{col}` | {audit['source_audit']['missing_by_column'][col]:,} rows |" for col in (
            "youth_perceived_impact_ordinal", "youth_perceived_social_time_code", "youth_primary_social_reason_code",
            "parent_avg_total_screen_hours", "ukhls_avg_loneliness_score", "mendeley_avg_crt_score", "interruption_avg_post_rt_seconds")],
        "", "The original Q7 code direction is 1 very positive, 2 rather positive, 3 neutral, 4 rather negative, 5 very negative. Q7 is a perceived impact question.", "",
        "## Cohort, labels and split", "",
        "| Step | Scenario rows | Distinct youths |", "|---|---:|---:|",
        *[f"| {item['filter']} | {item['rows']:,} | {item['youth']:,} |" for item in audit['fully_matched_filter_stages']],
        f"| Exclude neutral Q7 (code 3) | −{audit['excluded_neutral_rows']:,} | — |",
        f"| Exclude other/missing Q7 | −{audit['excluded_missing_or_other_rows']:,} | — |",
        f"| Eligible binary sample | {audit['eligible_scenario_rows']:,} | {audit['eligible_youth']:,} |", "",
        "Binary label `positive` combines original Q7 1/2; `negative` combines 4/5. Neutral and missing/other responses are excluded, not relabeled. This choice changes the population being modeled.", "",
        f"The fixed-seed (42) 80/20 stratified split holds out {audit['test_youth']:,} youths ({audit['test_rows']:,} scenario rows) and trains on {audit['train_youth']:,} youths ({audit['train_rows']:,} rows). All rows of each youth stay together in the outer split and all three CV folds. CV selects hyperparameters by **youth-level accuracy**. Per-youth probabilities are averaged over that youth's repeated rows before prediction. The held-out test gives each youth one vote. Row metrics in the audit are diagnostics only.", "",
        "## Features and preprocessing", "",
        "- Baseline: `youth_social_media_hours`, `country`, `gender_group`.",
        "- Priority 2 integrated: baseline plus FL579 youth perceived social time, primary reason, Q6b and Q10 selection flags; parent total screen time; UKHLS loneliness and GHQ means; Mendeley CRT and RSpan; interruption post-response time and accuracy delta.",
        "- Excluded: respondent/scenario IDs, Q7 target and derivatives, match/count fields, parent perceived-impact target-like mean, hour-band duplicate, and category fields not in the agreed feature sets. Age is constant in the fully matched cohort.",
        "- Numeric columns: training-fold median imputation; nominal country/gender and youth answer codes: one-hot encoding with unknown handling. Ordinal Logistic also scales numeric data and uses a degree-3 spline (four knots) for social-media hours. Preprocessors are fit only on training folds and saved with their models. No whole-export fit supplies supervised preprocessing statistics.",
        "- The Ordinal Logistic model has two ordered classes after grouping; it is fitted on CPU. XGBoost and CatBoost use GPU for fitting in this run. The model grid and chosen hyperparameters are retained in the local audit.", "",
        "## Held-out evaluation — one vote per youth", "",
        "| Model | Features | CV accuracy | Test accuracy | Macro F1 | Positive recall | Negative recall |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for name, result in audit["experiments"].items():
        model = name.rsplit("_baseline", 1)[0] if name.endswith("_baseline") else name.split("_priority2_integrated", 1)[0]
        setting = "Baseline" if name.endswith("_baseline") else "Priority 2 integrated"
        m = result["youth_test"]
        lines.append(f"| `{model}` | {setting} | {pct(result['cv_selected_mean_accuracy'])} | {pct(m['accuracy'])} | {pct(m['macro_f1'])} | {pct(m['class_recall']['positive'])} | {pct(m['class_recall']['negative'])} |")
    lines.extend(["", "**Confusion matrices:** rows are actual positive/negative; columns are predicted positive/negative. Each cell counts distinct youths.", "",
                  "| Model and features | Actual positive → positive | Actual positive → negative | Actual negative → positive | Actual negative → negative |",
                  "|---|---:|---:|---:|---:|"])
    for name, result in audit["experiments"].items():
        (pp, pn), (np, nn) = result["youth_test"]["confusion_matrix"]
        lines.append(f"| `{name}` | {pp} | {pn} | {np} | {nn} |")
    support = next(iter(audit["experiments"].values()))["youth_test"]["support"]
    lines.extend(["", f"Test class support (same held-out youths for every model): positive **{support['positive']}**, negative **{support['negative']}**.", "",
                  "### Chosen training settings", "",
                  "| Experiment | Selected parameters |", "|---|---|"])
    for name, result in audit["experiments"].items():
        settings = ", ".join(f"`{key}={value}`" for key, value in result["selected_parameters"].items())
        lines.append(f"| `{name}` | {settings} |")
    lines.extend(["", "The highest held-out accuracy in this six-run comparison is CatBoost with Priority 2 integrated features. This does not validate the independent-group matching assumption or prove that these summaries cause Q7.", "",
                  "## K-Means — descriptive scenarios", "",
                  "K-Means++ uses ten initializations, median numeric imputation, standardization and one-hot nominal fields. K=2–5 is compared by sampled silhouette for baseline/integrated; linked-vs-unlinked is fixed to K=2. Davies–Bouldin is reported as a diagnostic. These are unsupervised profile explorations, so supervised accuracy/recall are not applicable.", "",
                  "| Experiment | Scenario rows | Youths | Features | K | Silhouette | Davies–Bouldin | Cluster sizes (rows) |",
                  "|---|---:|---:|---|---:|---:|---:|---|"])
    for key, exp in cluster["experiments"].items():
        chosen = next(item for item in exp["grid"] if item["k"] == exp["selected_k"])
        sizes = ", ".join(str(item["rows"]) for item in exp["clusters"])
        lines.append(f"| `{key}` | {exp['rows']:,} | {exp['distinct_youth']:,} | {len(exp['features'])} columns | {exp['selected_k']} | {chosen['silhouette']:.3f} | {chosen['davies_bouldin']:.3f} | {sizes} |")
    lines.extend(["", "### Cluster descriptions", "",
                  "| Experiment | Cluster | Rows | Distinct youths in cluster | Fully linked rows | Mean youth hours |",
                  "|---|---:|---:|---:|---:|---:|"])
    for key, exp in cluster["experiments"].items():
        for item in exp["clusters"]:
            lines.append(f"| `{key}` | {item['id']} | {item['rows']:,} | {item['distinct_youth']:,} | {item['linked_row_pct']:.2f}% | {item['mean_youth_hours']:.2f} |")
    lines.extend(["", "`all_rows_baseline` includes every V1 scenario, including youths repeated across rows. `linked_vs_unlinked_k2` also uses the four match flags as input, so separation by linkage largely reflects the supplied flags; it is not an independently discovered ground truth. `priority2_integrated` uses fully matched rows, including neutral Q7 because clustering does not train on Q7. Cluster IDs are arbitrary; Q7 counts are descriptive and are calculated after assignment.", "",
                  "## Frontend and local LLM", "",
                  "The Streamlit **Machine Learning** page reads the current local audit, displays six-model metrics and matrices, and runs a selected fitted pipeline on a hypothetical input scenario. The **Youth Clusters** page reads the three current K-Means profiles. The **EDA Report** shows this report; historical SQL Gold descriptions are separately marked. The local Ollama endpoint receives aggregate model results and, on request, the hypothetical prediction with its probabilities. It is instructed to explain evidence and limitations; it does not train or alter predictions.", "",
                  "## Reproduction and limits", "",
                  "```powershell", "python backend/src/model/final_mart_prediction/training/train_final_mart_v1.py --algorithm all", "python backend/src/model/youth_clustering/final_v1_kmeans.py", "python backend/src/model/final_mart_prediction/testing_evaluation/build_final_report.py", "```", "",
                  "The local CSV and fitted `.joblib` artifacts stay outside Git. Scores can change with another export or split. Gold validation and current SQL Server counts require a separate database check. The independent source-group matching is a course-level analytical construction, not a verified person-to-person join; claims about individual cognition, loneliness or causal effects are unsupported.", ""])
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    return REPORT


if __name__ == "__main__":
    print(build())
