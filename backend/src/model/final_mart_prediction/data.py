"""Input audit, cohort selection, and deterministic youth aggregation."""

from pathlib import Path
import hashlib
import pandas as pd

if __package__:
    from .config import COLUMNS, FLAGS, KEY, TARGET, BASELINE, INTEGRATED
else:
    from config import COLUMNS, FLAGS, KEY, TARGET, BASELINE, INTEGRATED


class FinalMartData:
    def __init__(self, path, columns=COLUMNS, feature_columns=INTEGRATED):
        self.path = Path(path)
        self.columns = tuple(columns)
        self.feature_columns = tuple(feature_columns)

    def load(self):
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        first = pd.read_csv(self.path, header=None, nrows=1, encoding="utf-8-sig")
        if first.shape[1] != len(self.columns):
            raise ValueError(f"Expected {len(self.columns)} final-mart columns, got {first.shape[1]}")
        header = str(first.iat[0, 0]) == "final_mart_id"
        if header and tuple(first.iloc[0].astype(str)) != self.columns:
            raise ValueError("Final-mart CSV header does not match the required named schema")
        df = pd.read_csv(self.path, header=0 if header else None, names=self.columns,
                         na_values=["NULL", ""], encoding="utf-8-sig", low_memory=False)
        if df[KEY].isna().any() or df["final_mart_id"].isna().any():
            raise ValueError("Missing youth or final-mart row ID")
        if df["final_mart_id"].duplicated().any():
            raise ValueError("Duplicate final-mart row ID")
        numeric = [c for c in self.columns if c not in (KEY, "country", "gender_group", "crt_performance_group", "interruption_task_code")]
        for col in numeric:
            df[col] = pd.to_numeric(df[col], errors="raise")
        if (df["age_years"].notna() & ~df["age_years"].between(16, 18)).any():
            raise ValueError("Youth age outside 16–18")
        if (df["youth_social_media_hours"].notna() & ~df["youth_social_media_hours"].between(0, 24)).any():
            raise ValueError("Youth school-day social-media hours outside 0–24")
        for flag in FLAGS:
            if not df[flag].isin([0, 1]).all():
                raise ValueError(f"Invalid match flag: {flag}")
        if df.groupby(KEY)["fl579_youth_mart_id"].nunique(dropna=False).gt(1).any():
            raise ValueError("Youth respondent maps to conflicting mart IDs")
        youth_fields = ["age_years", "country", "gender_group", "youth_social_media_hours", TARGET]
        youth_fields += [c for c in ("youth_perceived_social_time_code", "youth_primary_social_reason_code") if c in df]
        indicators = [c for c in df if c.startswith(("youth_q6b_", "youth_q10_")) and c.endswith("_selected")]
        youth_fields += indicators
        for col in indicators:
            if not df[col].dropna().isin((0, 1)).all():
                raise ValueError(f"Invalid multi-select indicator: {col}")
        for col, domain in (("youth_perceived_social_time_code", (1, 2, 3)),
                            ("youth_primary_social_reason_code", tuple(range(1, 10)))):
            if col in df and not df[col].dropna().isin(domain).all():
                raise ValueError(f"Invalid source answer code: {col}")
        conflicts = df.groupby(KEY)[youth_fields].nunique(dropna=False).gt(1).any()
        if conflicts.any():
            raise ValueError(f"Conflicting youth fields across source rows: {list(conflicts[conflicts].index)}")
        return df

    def audit(self, df):
        counts = df.groupby(KEY).size()
        return {
            "input_file": self.path.name,
            "input_sha256": hashlib.sha256(self.path.read_bytes()).hexdigest(),
            "schema": {c: str(t) for c, t in df.dtypes.items()},
            "source_rows": int(len(df)), "unique_youth": int(df[KEY].nunique()),
            "repeated_youth": int(counts.gt(1).sum()), "max_rows_per_youth": int(counts.max()),
            "missing_by_column": {c: int(v) for c, v in df.isna().sum().items()},
            "age_youth": self._counts(df.drop_duplicates(KEY)["age_years"]),
            "q7_youth_raw": self._counts(df.drop_duplicates(KEY)[TARGET]),
            "match_flag_rows": {f: int(df[f].eq(1).sum()) for f in FLAGS},
            "numeric_ranges": {c: {"min": self._number(df[c].min()), "max": self._number(df[c].max())}
                               for c in df.select_dtypes(include="number") if c not in ("final_mart_id", "fl579_youth_mart_id")},
        }

    def select_cohort(self, df, fully_matched=True):
        stages = [{"filter": "source", "rows": int(len(df)), "youth": int(df[KEY].nunique())}]
        if not fully_matched:
            return df, stages
        selected = df
        for flag in FLAGS:
            selected = selected.loc[selected[flag].eq(1)].copy()
            stages.append({"filter": flag, "rows": int(len(selected)), "youth": int(selected[KEY].nunique())})
        if selected.empty:
            raise ValueError("No fully matched final-mart rows")
        return selected, stages

    def aggregate_youth(self, matched):
        # CRT tier and interruption task form scenario combinations. Average each
        # distinct tier once for cognition and each distinct tier-task once for RT.
        variable = {"final_mart_id", "crt_performance_group", "mendeley_response_count",
                    "mendeley_avg_crt_score", "mendeley_avg_rspan_score",
                    "interruption_task_code", "interruption_paired_task_count",
                    "interruption_participant_count", "interruption_avg_post_rt_seconds",
                    "interruption_avg_accuracy_delta", "rt_first_tertile_seconds",
                    "rt_second_tertile_seconds"}
        stable = [c for c in matched if c not in variable]
        conflicts = matched.groupby(KEY, dropna=False)[stable].nunique(dropna=False).gt(1).any()
        if conflicts.any():
            raise ValueError(f"Conflicting stable fields across youth rows: {list(conflicts[conflicts].index)}")
        youth = matched[stable].groupby(KEY, sort=True).first().reset_index()
        for categories, cols in ((("crt_performance_group",), ["mendeley_avg_crt_score", "mendeley_avg_rspan_score"]),
                                 (("crt_performance_group", "interruption_task_code"), ["interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta"])):
            inconsistent = matched.groupby([KEY, *categories], dropna=False)[cols].nunique(dropna=False).gt(1).any()
            if inconsistent.any():
                raise ValueError(f"Conflicting measures within {categories}: {list(inconsistent[inconsistent].index)}")
        crt = matched[[KEY, "crt_performance_group", "mendeley_avg_crt_score", "mendeley_avg_rspan_score"]].drop_duplicates()
        task = matched[[KEY, "crt_performance_group", "interruption_task_code", "interruption_avg_post_rt_seconds",
                        "interruption_avg_accuracy_delta"]].drop_duplicates()
        for source, cols in ((crt, ("mendeley_avg_crt_score", "mendeley_avg_rspan_score")),
                             (task, ("interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta"))):
            means = source.groupby(KEY)[list(cols)].mean()
            for col in cols:
                youth[col] = youth[KEY].map(means[col])
        if youth[KEY].duplicated().any() or len(youth) != matched[KEY].nunique():
            raise AssertionError("Aggregation failed to produce one row per youth")
        detail = {"matched_scenario_rows": int(len(matched)), "aggregated_youth": int(len(youth)),
                  "multi_scenario_youth": int(matched.groupby(KEY).size().gt(1).sum()),
                  "missing_after_aggregation": {c: int(v) for c, v in youth.isna().sum().items()},
                  "age_coverage": self._counts(youth["age_years"])}
        return youth, detail

    def select_features(self, youth):
        raw = youth[TARGET]
        valid = raw.isin([1, 2, 3, 4, 5])
        excluded = {"null_source_answer_unresolved": int(raw.isna().sum()), "explicit_dont_know_6": int(raw.eq(6).sum()),
                    "other_inapplicable": int((~valid & raw.notna() & ~raw.eq(6)).sum())}
        eligible = youth.loc[valid].copy()
        if eligible.empty:
            raise ValueError("No valid Q7 codes 1–5")
        for col in self.feature_columns:
            if col not in eligible:
                raise ValueError(f"Missing feature: {col}")
        return eligible, {"eligible_youth": int(len(eligible)), "q7_excluded": excluded,
                          "q7_support": self._counts(eligible[TARGET]),
                          "baseline_features": BASELINE, "integrated_features": self.feature_columns}

    @staticmethod
    def _number(value):
        return None if pd.isna(value) else float(value)

    @staticmethod
    def _counts(values):
        return {"missing" if pd.isna(k) else str(k): int(v) for k, v in values.value_counts(dropna=False).items()}


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(description="Audit and aggregate the final-mart CSV")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "output")
    args = parser.parse_args()
    data = FinalMartData(args.input)
    source = data.load()
    matched, stages = data.select_cohort(source)
    youth, aggregation = data.aggregate_youth(matched)
    eligible, eligibility = data.select_features(youth)
    result = {"input_audit": data.audit(source), "filter_stages": stages,
              "aggregation": aggregation, "eligibility": eligibility}
    destination = args.output / "data_audit.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Audited {len(source)} rows; {len(eligible)} eligible youths. Report: {destination}")
