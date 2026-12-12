"""Reproducible descriptive V2 EDA, separate from supervised model fitting."""
import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

MODEL = Path(__file__).resolve().parents[1] / "model/final_mart_prediction"
if str(MODEL) not in sys.path:
    sys.path.insert(0, str(MODEL))
from config import KEY, TARGET, FLAGS
from preprocessing.validation import load_v2
from preprocessing.schema import DEFAULT_INPUT, EXTRA_HOURS
from preprocessing.cohort import add_linkage
from preprocessing.aggregation import aggregate_youth, repetition_summary
from preprocessing.feature_sets import FEATURE_SETS


def table(frame):
    """Markdown without an optional tabulate dependency."""
    clean = frame.copy().round(4).fillna("")
    return "\n".join([
        "| " + " | ".join(map(str, clean.columns)) + " |",
        "| " + " | ".join(["---"] * len(clean.columns)) + " |",
        *["| " + " | ".join(map(str, row)) + " |" for row in clean.itertuples(index=False, name=None)],
    ])


def run(path=DEFAULT_INPUT, output=None):
    output = Path(output) if output else Path(__file__).parent / "output/final_v2"
    output.mkdir(parents=True, exist_ok=True)
    _, source, audit = load_v2(path)
    source = add_linkage(source)
    youth = aggregate_youth(source)
    populations = {"all": source, "fully_matched": source.loc[source._fully_matched],
                   "incomplete_linkage": source.loc[~source._fully_matched]}
    overview = pd.DataFrame([{"population": name, **repetition_summary(frame)}
                             for name, frame in populations.items() if len(frame)])
    overview.to_csv(output / "population_and_repetition.csv", index=False)
    patterns = youth.groupby("_linkage_pattern", dropna=False).size().rename("youth").reset_index()
    patterns.to_csv(output / "linkage_patterns.csv", index=False)
    # All group summaries are aggregates; respondent IDs stay out of EDA exports.
    grouped = []
    for dimension in ("_fully_matched", "age_years", "country", TARGET):
        for value, frame in source.groupby(dimension, dropna=False):
            grouped.append({"dimension": dimension, "value": str(value), **repetition_summary(frame)})
    pd.DataFrame(grouped).to_csv(output / "repetition_by_group.csv", index=False)
    missing, stats, targets, distributions, profiles, demographics = [], [], [], [], [], []
    lines = ["# Final mart V2 — descriptive EDA", "",
             f"Input SHA-256: `{audit['input_sha256']}`. Export inspection only; no live SQL reconciliation.", "",
             "## Populations and repetition", "", table(overview), "",
             "Fully matched means all four source flags are 1. Incomplete linkage includes partial linkage.",
             "Counts of scenario rows are not independent people. Group means are not personal cross-study measurements.",
             "## Linkage patterns", "", "Bit order: parent, UKHLS, Mendeley, interruption.", "", table(patterns)]
    for name, frame in populations.items():
        if frame.empty:
            continue
        unique = aggregate_youth(frame)
        for dimension in ("age_years", "country", "gender_group"):
            for value, count in unique[dimension].value_counts(dropna=False).items():
                demographics.append({"population": name, "dimension": dimension,
                                     "value": str(value), "youth": int(count),
                                     "percent": float(100 * count / len(unique))})
        for col in FEATURE_SETS["integrated"]:
            if not pd.api.types.is_numeric_dtype(unique[col]):
                continue
            s = unique[col]
            profiles.append({"population": name, "column": col,
                             "observed_youth": int(s.notna().sum()), "missing_youth": int(s.isna().sum()),
                             "min": s.min(), "median": s.median(), "mean": s.mean(), "max": s.max()})
        for grain, data in (("scenario", frame), ("youth", unique)):
            for col in frame.columns:
                if col.startswith("_") or col not in data:
                    continue
                missing.append({"population": name, "grain": grain, "column": col,
                                "missing": int(data[col].isna().sum()),
                                "percent": float(100 * data[col].isna().mean())})
            counts = data[TARGET].fillna("Missing").value_counts(dropna=False)
            for label, count in counts.items():
                targets.append({"population": name, "grain": grain, "q7": label,
                                "count": int(count), "percent": 100 * count / len(data)})
        for col in ("youth_social_media_hours", *EXTRA_HOURS):
            s = unique[col]
            q1, q3 = s.quantile([.25, .75]); iqr = q3 - q1
            stats.append({"population": name, "column": col, "youth": len(unique),
                          "missing": int(s.isna().sum()), "mean": s.mean(), "median": s.median(),
                          "std": s.std(), "min": s.min(), "q25": q1, "q75": q3, "max": s.max(),
                          "iqr_outliers": int(((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum())})
        counts = frame.groupby(KEY).size().value_counts().sort_index()
        for n, count in counts.items():
            distributions.append({"population": name, "scenario_rows_per_youth": int(n), "youth": int(count)})
        lines += ["", f"## {name}: one observation per youth", "",
                  table(unique[TARGET].fillna("Missing").value_counts().rename_axis("Q7").reset_index(name="youth"))]
    missing = pd.DataFrame(missing); stats = pd.DataFrame(stats)
    missing.to_csv(output / "missingness.csv", index=False)
    stats.to_csv(output / "hours_summary_youth.csv", index=False)
    pd.DataFrame(targets).to_csv(output / "q7_distribution.csv", index=False)
    pd.DataFrame(distributions).to_csv(output / "repetition_distribution.csv", index=False)
    pd.DataFrame(profiles).to_csv(output / "feature_profile_youth.csv", index=False)
    pd.DataFrame(demographics).to_csv(output / "demographics_youth.csv", index=False)
    lines += ["", "## Activity hours — unique youths", "", table(stats), "",
              "Potential IQR outliers are reported, not deleted. Valid 0–24 hour answers can still need source review.",
              "Activities may overlap; summing activities does not establish unique screen time."]
    numeric = ["youth_social_media_hours", *EXTRA_HOURS]
    youth[numeric].corr(method="spearman").to_csv(output / "hours_spearman.csv")
    fig, axes = plt.subplots(2, 4, figsize=(17, 8))
    for ax, col in zip(axes.flat, numeric):
        low, high = youth[col].min(), youth[col].max()
        edges = np.linspace(low, high if high > low else low + 1, 21)
        for label, matched in (("Fully matched", True), ("Incomplete", False)):
            values = youth.loc[youth._fully_matched.eq(matched), col].dropna()
            if len(values):
                ax.hist(values, bins=edges, density=True, alpha=.45, label=label)
        ax.set_title(col.replace("youth_", "").replace("_", " "), fontsize=8)
        ax.set_xlabel("Hours"); ax.set_ylabel("Density")
    axes.flat[0].legend(fontsize=7); fig.tight_layout()
    fig.savefig(output / "hours_by_linkage.png", dpi=150); plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    for label, matched in (("Fully matched", True), ("Incomplete", False)):
        counts = source.loc[source._fully_matched.eq(matched)].groupby(KEY).size().value_counts().sort_index()
        ax.plot(counts.index, counts.values, marker="o", label=label)
    ax.set(xlabel="Scenario rows per youth", ylabel="Number of youths", title="Repetition by linkage")
    ax.legend(); fig.tight_layout(); fig.savefig(output / "repetition.png", dpi=150); plt.close(fig)
    for name, frame in populations.items():
        if frame.empty: continue
        unique = aggregate_youth(frame)
        bands = pd.cut(unique.youth_social_media_hours, [-.001, 1, 3, 5, 24],
                       labels=["0-<1", "1-<3", "3-<5", "5-24"], right=False)
        # Include the valid endpoint 24 explicitly.
        bands = bands.astype("object").where(unique.youth_social_media_hours.ne(24), "5-24")
        counts = pd.crosstab(bands.rename("hours_band"), unique[TARGET].fillna("Missing"))
        counts.to_csv(output / f"q7_by_hours_{name}.csv")
        proportions = counts.div(counts.sum(axis=1), axis=0)
        proportions.to_csv(output / f"q7_by_hours_share_{name}.csv")
    duration = pd.read_csv(output / "q7_by_hours_share_all.csv", index_col=0)
    duration = duration.rename(columns={"1.0": "Very positive", "2.0": "Rather positive", "3.0": "Neutral",
                                        "4.0": "Rather negative", "5.0": "Very negative", "Missing": "Missing / other"})
    fig, ax = plt.subplots(figsize=(10, 5))
    duration.plot.bar(stacked=True, ax=ax, colormap="viridis", ylim=(0, 1))
    ax.set(xlabel="School-day social-media hours", ylabel="Share of distinct youths",
           title="Q7 distribution within duration bands - one response per youth")
    ax.legend(title="Perceived impact", bbox_to_anchor=(1.02, 1), loc="upper left")
    fig.tight_layout(); fig.savefig(output / "q7_duration.png", dpi=180); plt.close(fig)
    lines += ["", "## Duration and perceived impact", "",
              "Within-band percentages use distinct youths, including neutral and missing responses. This is descriptive, not causal.",
              "", table((duration * 100).reset_index()), "", "![Duration and Q7](q7_duration.png)"]
    lines += ["", "## Figures", "", "![Hours by linkage](hours_by_linkage.png)", "",
              "![Repetition](repetition.png)", "", "## Interpretation limits", "",
              "This is unweighted descriptive EDA, not a causal test or model selection procedure.",
              "Q7 is perceived impact; neutral and missing remain visible here even though binary training excludes them.",
              "Different ages/linkage populations can confound comparisons. Fully matched V2 youths are age 18.",
              "EDA does not fit imputers/scalers for training. No original CSV values are changed."]
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        from markdown_it import MarkdownIt
        html = MarkdownIt("commonmark").enable("table").render("\n".join(lines))
        (output / "report.html").write_text('<meta charset="utf-8"><style>body{font-family:Arial;margin:30px}table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:5px}img{max-width:100%}</style>' + html, encoding="utf-8")
    except ImportError:
        pass
    (output / "audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(overview.to_string(index=False), flush=True)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    print(f"EDA report: {run(args.input, args.output)}")
