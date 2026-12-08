"""Rebuild the final-mart EDA from the live main-db Gold views.

Only aggregate tables and figures are written. Source rows stay in memory.
"""

from __future__ import annotations

import argparse
import os
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from dotenv import load_dotenv


VIEWS = {
    "final": "gold.v_five_source_final_mart",
    "youth": "gold.v_eb_youth_16_18",
    "parent": "gold.v_eb_parent_reported_child_16_18",
    "ukhls": "gold.v_ukhls_16_18",
    "mendeley": "gold.v_nature_mendeley_memory_task_mart",
    "interruption": "gold.v_nature_interruption_paired",
}
KEYS = {
    "youth": ["source_person_id"],
    "parent": ["source_person_id"],
    "ukhls": ["source_person_id", "wave_number"],
    "mendeley": ["source_person_id"],
    "interruption": ["source_participant_id", "task_code"],
    "final": ["final_mart_id"],
}


def connect():
    import pyodbc

    load_dotenv(Path(__file__).resolve().parents[3] / "frontend" / ".env")
    server = os.getenv("BRAIN_ROT_SQL_SERVER")
    if not server:
        raise RuntimeError("Set BRAIN_ROT_SQL_SERVER to the working SSMS server name.")
    driver = os.getenv("BRAIN_ROT_ODBC_DRIVER", "ODBC Driver 18 for SQL Server")
    parts = [f"DRIVER={{{driver}}}", f"SERVER={server}", "DATABASE=main-db",
             "Encrypt=yes", "ApplicationIntent=ReadOnly",
             "TrustServerCertificate=" + ("yes" if os.getenv("BRAIN_ROT_SQL_TRUST_SERVER_CERTIFICATE") == "1" else "no")]
    if os.getenv("BRAIN_ROT_SQL_AUTH", "trusted") == "trusted":
        parts.append("Trusted_Connection=yes")
    elif os.getenv("BRAIN_ROT_SQL_AUTH") == "password":
        user, password = os.getenv("BRAIN_ROT_SQL_USER"), os.getenv("BRAIN_ROT_SQL_PASSWORD")
        if not user or not password:
            raise RuntimeError("SQL authentication requires BRAIN_ROT_SQL_USER and BRAIN_ROT_SQL_PASSWORD.")
        parts.extend([f"UID={user}", f"PWD={password}"])
    else:
        raise RuntimeError("BRAIN_ROT_SQL_AUTH must be trusted or password.")
    return pyodbc.connect(";".join(parts), timeout=8, autocommit=True)


def load_views(connection):
    frames = {}
    for name, view in VIEWS.items():
        cursor = connection.cursor()
        try:
            cursor.execute(f"SELECT * FROM {view}")  # identifiers are fixed above
            columns = [item[0] for item in cursor.description]
            frames[name] = pd.DataFrame.from_records(cursor.fetchall(), columns=columns)
        finally:
            cursor.close()
    return frames


def number(frame, column):
    return pd.to_numeric(frame[column], errors="coerce")


def count_bad(frame, column, lower=None, upper=None, positive=False):
    values = number(frame, column)
    bad = values.notna() & ((values <= 0) if positive else pd.Series(False, index=frame.index))
    if lower is not None:
        bad |= values.notna() & values.lt(lower)
    if upper is not None:
        bad |= values.notna() & values.gt(upper)
    return int(bad.sum())


def quality(frames):
    rules = {
        "youth": [("age_years", 16, 18, False), ("usage_hours", 0, 24, False),
                  ("perceived_impact_ordinal", 1, 5, False)],
        "parent": [("age_years", 16, 18, False), ("screen_hours", 0, 24, False),
                   ("child_perceived_impact_ordinal", 1, 5, False)],
        "ukhls": [("age_years", 16, 18, False), ("loneliness_score", 1, 3, False),
                  ("ghq_caseness_score", 0, 12, False)],
        "mendeley": [("age_years", 18, 18, False), ("usage_hours", 0, 24, False),
                     ("cognitive_reflection_crt_score", 0, 3, False),
                     ("working_memory_rspan_score", 0, 1, False)],
        "interruption": [("pre_accuracy", 0, 1, False), ("post_accuracy", 0, 1, False),
                         ("pre_mean_rt_seconds", None, None, True),
                         ("post_mean_rt_seconds", None, None, True),
                         ("accuracy_delta", -1, 1, False)],
        "final": [("age_years", 16, 18, False), ("youth_social_media_hours", 0, 24, False)],
    }
    records = []
    for source, frame in frames.items():
        keys = KEYS[source]
        for field in keys:
            if field not in frame:
                raise ValueError(f"{VIEWS[source]} is missing key {field}")
        for field, low, high, positive in rules[source]:
            if field not in frame:
                raise ValueError(f"{VIEWS[source]} is missing measure {field}")
            records.append({"source": source, "column": field,
                            "null_rows": int(frame[field].isna().sum()),
                            "invalid_nonnull_rows": count_bad(frame, field, low, high, positive)})
    return pd.DataFrame(records)


def save_chart(path, title, x_label, y_label):
    plt.title(title)
    plt.xlabel(x_label)
    plt.ylabel(y_label)
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()


def plot_age(frames, output):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for offset, (source, age_column) in enumerate((("youth", "age_years"), ("parent", "age_years"),
                                                   ("ukhls", "age_years"), ("mendeley", "age_years"))):
        frame = frames[source].drop_duplicates(KEYS[source])
        counts = number(frame, age_column).value_counts().reindex([16, 17, 18], fill_value=0)
        ax.bar([age - .3 + offset * .2 for age in counts.index], counts.values,
               width=.19, label=source)
    ax.set_xticks([16, 17, 18])
    ax.legend()
    save_chart(output / "age_counts.png", "Distinct source respondents by age", "Age", "People / source responses")


def plot_hours(frames, output):
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), sharey=True)
    for ax, (source, field, title) in zip(axes, (
        ("youth", "usage_hours", "Youth: social media (weekday)"),
        ("parent", "screen_hours", "Parent: total screen time"),
        ("mendeley", "usage_hours", "Mendeley: social media (daily)"),
    )):
        frame = frames[source].drop_duplicates(KEYS[source])
        grouped = frame.assign(_age=number(frame, "age_years"), _hours=number(frame, field)).groupby("_age")["_hours"].mean()
        ax.bar([str(age) for age in (16, 17, 18)],
               [grouped.get(age, float("nan")) for age in (16, 17, 18)])
        ax.set_title(title)
        ax.set_xlabel("Age")
    axes[0].set_ylabel("Mean reported hours")
    fig.tight_layout()
    fig.savefig(output / "mean_hours_by_age.png", dpi=160)
    plt.close(fig)


def plot_scatter(frames, output):
    # Bubble scatter uses aggregated age x hour bands; no person is plotted.
    youth = frames["youth"].drop_duplicates(KEYS["youth"])
    age = number(youth, "age_years")
    hours = number(youth, "usage_hours")
    groups = pd.DataFrame({"age": age, "hour_band": hours.floordiv(1)}).dropna().groupby(["age", "hour_band"]).size().reset_index(name="count")
    plt.figure(figsize=(8, 5))
    plt.scatter(groups["age"], groups["hour_band"], s=groups["count"].clip(lower=1) * 2,
                c=groups["count"], cmap="viridis", alpha=.65, edgecolors="white")
    plt.colorbar(label="Respondents in age × hour band")
    plt.xticks([16, 17, 18])
    save_chart(output / "usage_scatter.png", "Youth age × social-media hour bands", "Age", "Hour band start")


def plot_q7(frames, output):
    youth = frames["youth"].drop_duplicates(KEYS["youth"])
    duration = number(youth, "usage_hours")
    bands = pd.cut(duration, [-.001, 1, 3, 5, 24.001], labels=["<1", "1–<3", "3–<5", "5–24"], right=False)
    # Q7 source answer includes the non-ordinal categories. Use the actual source field.
    answers = youth["perceived_impact_source_answer"].astype("string").str.strip()
    lookup = {"1": "1 Very positive", "2": "2 Rather positive", "3": "3 Neutral",
              "4": "4 Rather negative", "5": "5 Very negative", "6": "Don't know",
              ".a": "Inapplicable", "Very positive": "1 Very positive",
              "Rather positive": "2 Rather positive", "Neither positive nor negative": "3 Neutral",
              "Rather negative": "4 Rather negative", "Very negative": "5 Very negative"}
    category = answers.map(lookup).fillna("Missing / other")
    table = pd.crosstab(bands, category)
    table.to_csv(output / "q7_by_duration_aggregate.csv")
    if len(table):
        table.div(table.sum(axis=1), axis=0).plot(kind="bar", stacked=True, figsize=(10, 5))
        plt.legend(bbox_to_anchor=(1.02, 1), loc="upper left")
        save_chart(output / "q7_by_duration.png", "Q7 shares within social-media hour bands", "Hours", "Share")
    return table


def markdown_table(frame):
    if frame.empty:
        return "No rows."
    columns = [str(column) for column in frame.columns]
    def cells(row):
        return "| " + " | ".join(str(value).replace("|", "\\|").replace("\n", " ")
                                if pd.notna(value) else "—" for value in row) + " |"
    return "\n".join([cells(columns), cells(["---"] * len(columns)),
                      *(cells(row) for row in frame.itertuples(index=False, name=None))])


def report(frames, output):
    required = set(VIEWS)
    if set(frames) != required:
        raise ValueError(f"Expected all six Gold views; missing: {sorted(required - set(frames))}")
    output.mkdir(parents=True, exist_ok=True)
    checks = quality(frames)
    plot_age(frames, output)
    plot_hours(frames, output)
    plot_scatter(frames, output)
    q7 = plot_q7(frames, output)

    counts = []
    for name, frame in frames.items():
        person_column = "source_participant_id" if name == "interruption" else (
            "fl579_youth_mart_id" if name == "final" else "source_person_id")
        counts.append({"source": name, "rows": len(frame),
                       "distinct_people_within_source": frame[person_column].nunique(dropna=True),
                       "distinct_source_keys": len(frame.drop_duplicates(KEYS[name])),
                       "duplicate_key_rows": int(frame.duplicated(KEYS[name]).sum())})
    counts = pd.DataFrame(counts)
    final = frames["final"]
    youth = frames["youth"].drop_duplicates(KEYS["youth"])
    experiment = frames["interruption"]
    repeated_youth = int(final.duplicated(["fl579_youth_mart_id"]).sum())
    integration = pd.DataFrame([
        {"source": name, "match_rule": rule,
         "matched_distinct_youth": final.loc[final[flag].eq(1), "fl579_youth_mart_id"].nunique(),
         "final_rows_with_match": int(final[flag].eq(1).sum())}
        for name, flag, rule in (
            ("FL579 parents", "parent_matched", "child age + country + child gender + social-use yes/no"),
            ("UKHLS Wave 15", "ukhls_matched", "person age + gender; country is not used"),
            ("Mendeley age 18", "mendeley_matched", "age + floor of daily social-media hours"),
            ("Interruption experiment", "interruption_matched", "Mendeley CRT tier = task-specific post-RT speed tier"),
        )
    ])
    experiment_multi_task = int(experiment.groupby("source_participant_id")["task_code"].nunique().gt(1).sum())
    source_scoped_total = sum(frames[name]["source_person_id"].nunique(dropna=True)
                              for name in ("youth", "parent", "ukhls", "mendeley")) + experiment["source_participant_id"].nunique(dropna=True)

    age_counts = pd.concat([
        pd.DataFrame({"source": name, "age": number(frames[name].drop_duplicates(KEYS[name]), "age_years")})
        for name in ("youth", "parent", "ukhls", "mendeley")
    ]).groupby(["source", "age"], dropna=False).size().reset_index(name="count")
    q7_counts = youth["perceived_impact_source_answer"].astype("string").fillna("Missing").value_counts(dropna=False).rename_axis("response").reset_index(name="count")
    parent_impact = frames["parent"]["child_perceived_impact_ordinal"].value_counts(dropna=False).rename_axis("parent_q6_ordinal").reset_index(name="count")
    ukhls = frames["ukhls"]
    for column in ("loneliness_score", "ghq_caseness_score"):
        ukhls[column] = number(ukhls, column)
    ukhls_scores = ukhls.groupby(["age_years", "gender_group"], dropna=False)[["loneliness_score", "ghq_caseness_score"]].mean().reset_index()
    mendeley = frames["mendeley"]
    for column in ("usage_hours", "cognitive_reflection_crt_score", "working_memory_rspan_score"):
        mendeley[column] = number(mendeley, column)
    memory = mendeley.groupby("age_years", dropna=False)[["usage_hours", "cognitive_reflection_crt_score", "working_memory_rspan_score"]].mean().reset_index()
    for column in ("pre_accuracy", "post_accuracy", "pre_mean_rt_seconds", "post_mean_rt_seconds"):
        experiment[column] = number(experiment, column)
    paired = experiment.groupby(["interrupt_group", "task_code"], dropna=False).agg(
        participants=("source_participant_id", "nunique"),
        pre_accuracy=("pre_accuracy", "mean"), post_accuracy=("post_accuracy", "mean"),
        pre_rt_seconds=("pre_mean_rt_seconds", "mean"), post_rt_seconds=("post_mean_rt_seconds", "mean")
    ).reset_index()

    if not ukhls_scores.empty:
        ukhls_scores.groupby("age_years")["loneliness_score"].mean().plot(kind="bar", figsize=(7, 4))
        save_chart(output / "ukhls_loneliness_by_age.png", "UKHLS mean loneliness by age", "Age", "Mean loneliness score")
    if not mendeley.empty:
        plt.figure(figsize=(7, 4))
        counts = mendeley.groupby(["usage_hours", "cognitive_reflection_crt_score"]).size().reset_index(name="n")
        plt.scatter(counts["usage_hours"], counts["cognitive_reflection_crt_score"], s=counts["n"] * 24, alpha=.6)
        save_chart(output / "mendeley_hours_crt.png", "Mendeley hours and CRT", "Daily social-media hours", "CRT score (0–3)")
    if not paired.empty:
        paired.assign(group_task=paired["interrupt_group"].astype(str) + " / " + paired["task_code"].astype(str)).set_index("group_task")[["pre_rt_seconds", "post_rt_seconds"]].plot(kind="bar", figsize=(10, 4))
        save_chart(output / "interruption_rt.png", "Interruption: paired pre/post mean RT", "Interruption / task", "Response time (seconds)")

    pieces = [
        "# Final mart exploratory data analysis",
        f"Generated: {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} from live `[main-db]` Gold views. No sampled CSV was used.",
        "## Scope and row grain",
        "The final view is anchored on FL579 youth. It may repeat a youth for each matching Mendeley CRT tier and interruption task; it does not link identities across studies. All summaries below use the original source marts unless explicitly marked final.",
        f"Final mart rows: **{len(final):,}**. Distinct youth represented: **{final['fl579_youth_mart_id'].nunique():,}**. Extra youth rows due to the join: **{repeated_youth:,}**.",
        "## How the five datasets were integrated",
        "The final view starts from FL579 youth aged 16–18 and uses LEFT JOINs to add source-group summaries. A match means comparable group values, not the same person. The table below counts distinct youth with at least one match separately from repeated final rows.",
        markdown_table(integration),
        "FL579 parents report the *child's* age, gender and social-use yes/no. Their `screen_hours` is estimated total screen time, so it is not matched numerically to youth social-media hours. UKHLS contributes age/gender wellbeing summaries; its GB country value is not joined to the FL579 country. Mendeley contributes age-18 summaries in one-hour social-media bands. Its gender mapping (1 = female, 2 = male) is an assumption based on sample sizes, not source-verified; gender is not a join key. The interruption experiment has no documented age, country or social-media hours; its task-specific response-time tertile is compared with Mendeley CRT tier (`low`, `medium`, `high`), which links performance groups rather than equal scores or participants.",
        "## Source coverage and distinct participants",
        markdown_table(counts),
        f"Sum of source-scoped distinct participant counts: **{source_scoped_total:,}**. This is not a globally deduplicated person count. No cross-source person key exists, so the number of people participating in more than one independent study is **not identifiable**. Within the interruption experiment, **{experiment_multi_task:,}** participants have records for more than one task.",
        "## Age and reported hours",
        markdown_table(age_counts),
        "![Age counts](age_counts.png)",
        "![Mean hours by age](mean_hours_by_age.png)",
        "Youth weekday social-media hours, parent-estimated total screen hours, and Mendeley daily social-media hours are distinct constructs. Do not pool their means.",
        "## Data quality",
        "Duplicate key rows are counted within each source's documented grain; repeated youth in the final view are an expected join result. Nulls are reported per selected analytical field, separately from non-null values outside documented ranges.",
        markdown_table(checks),
        "## FL579 youth: duration and Q7",
        markdown_table(q7_counts),
        "Q7 1–5 ranges from very positive to very negative perceived impact. Don't know, inapplicable, and missing are separate. Q7 does not measure a clinical diagnosis or causality.",
        markdown_table(q7.reset_index().rename(columns={"row_0": "duration_band"})),
        "![Q7 by duration](q7_by_duration.png)" if (output / "q7_by_duration.png").exists() else "No Q7 duration chart: no valid duration bands.",
        "## FL579 parents",
        "Parent Q6 perceived child impact (not youth Q7):", markdown_table(parent_impact),
        "The hour measure is estimated *total screen time*, not social-media hours.",
        "## UKHLS wellbeing", markdown_table(ukhls_scores),
        "![UKHLS loneliness by age](ukhls_loneliness_by_age.png)" if (output / "ukhls_loneliness_by_age.png").exists() else "No UKHLS chart: no rows.",
        "GHQ caseness is a survey score, not a clinical diagnosis. UKHLS social-media hours are unavailable in the loaded mart.",
        "## Mendeley cognition", markdown_table(memory),
        "![Mendeley hours and CRT](mendeley_hours_crt.png)" if (output / "mendeley_hours_crt.png").exists() else "No Mendeley chart: no rows.",
        "CRT is 0–3 and RSPAN is 0–1. Mendeley participants cannot be identified in the interruption experiment.",
        "## Interruption experiment", markdown_table(paired),
        "![Interruption response time](interruption_rt.png)" if (output / "interruption_rt.png").exists() else "No interruption chart: no rows.",
        "The experiment has no documented age. Pre/post changes are paired within participant and task; group comparisons are descriptive.",
        "## Mining readiness scatter", "![Usage scatter](usage_scatter.png)",
        "Each bubble is an age × hour-band aggregate, sized by count. It reveals coverage and concentration. A scatter plot alone cannot select the number of clusters; choose features and K using training-only validation after this EDA.",
        "## Interpretation and limitations",
        "This EDA identifies distributions, missingness, invalid values and descriptive patterns. Cross-study joins are group comparisons, not joined people. Reported associations cannot establish causation. Survey weights are not applied in this unweighted exploratory report.",
    ]
    path = output / "eda_report.md"
    path.write_text("\n\n".join(pieces) + "\n", encoding="utf-8")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("output"))
    args = parser.parse_args()
    try:
        with connect() as connection:
            frames = load_views(connection)
    except Exception as exc:
        raise SystemExit("Could not read all Gold views in [main-db]. Check that SQL Server is running, "
                         "the SSMS server name in frontend/.env is correct, and the six views exist. "
                         f"Detail: {type(exc).__name__}") from None
    print(report(frames, args.output))


if __name__ == "__main__":
    main()
