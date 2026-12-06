"""Input audit, cohort selection, raw FL579 merge, and deterministic youth aggregation."""

from pathlib import Path
import hashlib
import pandas as pd

if __package__:
    from .config import COLUMNS, FLAGS, KEY, RAW_KEY, RAW_TARGET, TARGET, BASELINE, INTEGRATED
    from .raw_features import MART_CONTEXT_COLS, parse_q7_series
else:
    from config import COLUMNS, FLAGS, KEY, RAW_KEY, RAW_TARGET, TARGET, BASELINE, INTEGRATED
    from raw_features import MART_CONTEXT_COLS, parse_q7_series


VARIABLE_SCENARIO_COLS = {
    "final_mart_id", "crt_performance_group", "mendeley_response_count",
    "mendeley_avg_crt_score", "mendeley_avg_rspan_score",
    "interruption_task_code", "interruption_paired_task_count",
    "interruption_participant_count", "interruption_avg_post_rt_seconds",
    "interruption_avg_accuracy_delta", "rt_first_tertile_seconds",
    "rt_second_tertile_seconds",
}


class FinalMartData:
    def __init__(self, path):
        self.path = Path(path)

    def load(self):
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        first = pd.read_csv(self.path, header=None, nrows=1, encoding="utf-8-sig")
        if first.shape[1] != len(COLUMNS):
            raise ValueError(f"Expected {len(COLUMNS)} final-mart columns, got {first.shape[1]}")
        header = str(first.iat[0, 0]) == "final_mart_id"
        if header and tuple(first.iloc[0].astype(str)) != COLUMNS:
            raise ValueError("Final-mart CSV header does not match the required named schema")
        df = pd.read_csv(
            self.path, header=0 if header else None, names=COLUMNS,
            na_values=["NULL", ""], encoding="utf-8-sig", low_memory=False,
        )
        if df[KEY].isna().any() or df["final_mart_id"].isna().any():
            raise ValueError("Missing youth or final-mart row ID")
        if df["final_mart_id"].duplicated().any():
            raise ValueError("Duplicate final-mart row ID")
        numeric = [
            c for c in COLUMNS
            if c not in (KEY, "country", "gender_group", "crt_performance_group", "interruption_task_code")
        ]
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
            "source_rows": int(len(df)),
            "unique_youth": int(df[KEY].nunique()),
            "repeated_youth": int(counts.gt(1).sum()),
            "max_rows_per_youth": int(counts.max()),
            "missing_by_column": {c: int(v) for c, v in df.isna().sum().items()},
            "age_youth": self._counts(df.drop_duplicates(KEY)["age_years"]),
            "q7_youth_raw": self._counts(df.drop_duplicates(KEY)[TARGET]),
            "match_flag_rows": {f: int(df[f].eq(1).sum()) for f in FLAGS},
            "numeric_ranges": {
                c: {"min": self._number(df[c].min()), "max": self._number(df[c].max())}
                for c in df.select_dtypes(include="number")
                if c not in ("final_mart_id", "fl579_youth_mart_id")
            },
        }

    def select_cohort(self, df):
        stages = [{"filter": "source", "rows": int(len(df)), "youth": int(df[KEY].nunique())}]
        selected = df
        for flag in FLAGS:
            selected = selected.loc[selected[flag].eq(1)].copy()
            stages.append({"filter": flag, "rows": int(len(selected)), "youth": int(selected[KEY].nunique())})
        if selected.empty:
            raise ValueError("No fully matched final-mart rows")
        return selected, stages

    def _aggregate_rows(self, rows: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
        stable = [c for c in rows if c not in VARIABLE_SCENARIO_COLS]
        conflicts = rows.groupby(KEY, dropna=False)[stable].nunique(dropna=False).gt(1).any()
        if conflicts.any():
            raise ValueError(f"Conflicting stable fields across youth rows: {list(conflicts[conflicts].index)}")
        youth = rows[stable].groupby(KEY, sort=True).first().reset_index()

        # Check consistency within distinct scenarios only where scenario keys are non-null
        crt_rows = rows.loc[rows["crt_performance_group"].notna(),
                            [KEY, "crt_performance_group", "mendeley_avg_crt_score", "mendeley_avg_rspan_score"]]
        if not crt_rows.empty:
            inconsistent_crt = crt_rows.groupby([KEY, "crt_performance_group"], dropna=False)[
                ["mendeley_avg_crt_score", "mendeley_avg_rspan_score"]
            ].nunique(dropna=False).gt(1).any()
            if inconsistent_crt.any():
                raise ValueError(f"Conflicting measures within crt_performance_group: {list(inconsistent_crt[inconsistent_crt].index)}")
            crt_means = crt_rows.drop_duplicates().groupby(KEY)[["mendeley_avg_crt_score", "mendeley_avg_rspan_score"]].mean()
            for col in ("mendeley_avg_crt_score", "mendeley_avg_rspan_score"):
                youth[col] = youth[KEY].map(crt_means[col])
        else:
            youth["mendeley_avg_crt_score"] = float("nan")
            youth["mendeley_avg_rspan_score"] = float("nan")

        task_rows = rows.loc[rows["interruption_task_code"].notna(),
                             [KEY, "crt_performance_group", "interruption_task_code",
                              "interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta"]]
        if not task_rows.empty:
            inconsistent_task = task_rows.groupby([KEY, "crt_performance_group", "interruption_task_code"], dropna=False)[
                ["interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta"]
            ].nunique(dropna=False).gt(1).any()
            if inconsistent_task.any():
                raise ValueError(f"Conflicting measures within interruption scenario: {list(inconsistent_task[inconsistent_task].index)}")
            task_means = task_rows.drop_duplicates().groupby(KEY)[
                ["interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta"]
            ].mean()
            for col in ("interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta"):
                youth[col] = youth[KEY].map(task_means[col])
        else:
            youth["interruption_avg_post_rt_seconds"] = float("nan")
            youth["interruption_avg_accuracy_delta"] = float("nan")

        if youth[KEY].duplicated().any() or len(youth) != rows[KEY].nunique():
            raise AssertionError("Aggregation failed to produce one row per youth")
        detail = {
            "matched_scenario_rows": int(len(rows)),
            "aggregated_youth": int(len(youth)),
            "multi_scenario_youth": int(rows.groupby(KEY).size().gt(1).sum()),
            "missing_after_aggregation": {c: int(v) for c, v in youth.isna().sum().items()},
            "age_coverage": self._counts(youth["age_years"]),
        }
        return youth, detail

    def aggregate_youth(self, matched):
        return self._aggregate_rows(matched)

    def aggregate_all_youth(self, source):
        """Deduplicate all final-mart youths (ages 16-18) without dropping unmatched rows."""
        return self._aggregate_rows(source)

    def select_features(self, youth):
        raw = youth[TARGET]
        valid = raw.isin([1, 2, 3, 4, 5])
        excluded = {
            "null_source_answer_unresolved": int(raw.isna().sum()),
            "explicit_dont_know_6": int(raw.eq(6).sum()),
            "other_inapplicable": int((~valid & raw.notna() & ~raw.eq(6)).sum()),
        }
        eligible = youth.loc[valid].copy()
        if eligible.empty:
            raise ValueError("No valid Q7 codes 1–5")
        for col in INTEGRATED:
            if col not in eligible:
                raise ValueError(f"Missing feature: {col}")
        return eligible, {
            "eligible_youth": int(len(eligible)),
            "q7_excluded": excluded,
            "q7_support": self._counts(eligible[TARGET]),
            "baseline_features": BASELINE,
            "integrated_features": INTEGRATED,
        }

    @staticmethod
    def load_raw_youth(raw_path: str | Path) -> tuple[pd.DataFrame, dict]:
        """Load ZA9166_youths_v1-0-0.csv, validate unique respondent IDs, and parse Q7."""
        path = Path(raw_path)
        if not path.is_file():
            raise FileNotFoundError(path)
        raw = pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
        if RAW_KEY not in raw or RAW_TARGET not in raw:
            raise ValueError(f"Raw youth CSV must include {RAW_KEY!r} and {RAW_TARGET!r}")
        raw[RAW_KEY] = pd.to_numeric(raw[RAW_KEY], errors="raise")
        if raw[RAW_KEY].isna().any() or raw[RAW_KEY].duplicated().any():
            raise ValueError("Raw youth CSV has missing or duplicate uniqid values")
        raw[RAW_KEY] = raw[RAW_KEY].astype("int64")
        raw[TARGET] = parse_q7_series(raw[RAW_TARGET])
        audit = {
            "raw_file": path.name,
            "raw_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "raw_rows": int(len(raw)),
            "raw_columns": int(raw.shape[1]),
            "valid_q7_rows": int(raw[TARGET].isin([1, 2, 3, 4, 5]).sum()),
            "excluded_q7_rows": int((~raw[TARGET].isin([1, 2, 3, 4, 5])).sum()),
        }
        return raw, audit

    @staticmethod
    def merge_with_raw(mart_youth: pd.DataFrame, raw_df: pd.DataFrame) -> pd.DataFrame:
        """Join deduplicated final-mart youth rows with raw survey records on respondent ID."""
        merged = mart_youth.merge(
            raw_df, left_on=KEY, right_on=RAW_KEY, how="inner", suffixes=("", "_raw")
        )
        if len(merged) != len(mart_youth):
            raise ValueError(
                f"Expected 1:1 overlap between final-mart youths ({len(mart_youth)}) and raw survey ({len(merged)})"
            )
        both_valid = merged[TARGET].notna() & merged[f"{TARGET}_raw"].notna()
        if (merged.loc[both_valid, TARGET].astype(int) != merged.loc[both_valid, f"{TARGET}_raw"].astype(int)).any():
            raise ValueError("Conflicting Q7 values between final-mart and raw youth CSV")
        return merged

    @staticmethod
    def build_full_raw_cohort(raw_df: pd.DataFrame, mart_youth: pd.DataFrame | None = None) -> pd.DataFrame:
        """Keep all valid Q7 youths from ZA9166 (ages 13-18) and left-join final-mart summaries."""
        eligible = raw_df.loc[raw_df[TARGET].isin([1, 2, 3, 4, 5])].copy()
        eligible[KEY] = eligible[RAW_KEY]
        if mart_youth is not None:
            ctx_cols = [KEY, "age_years", "youth_social_media_hours", *[c for c in MART_CONTEXT_COLS if c in mart_youth]]
            eligible = eligible.merge(mart_youth[ctx_cols], on=KEY, how="left")
            eligible["in_final_mart"] = eligible["parent_matched"].notna().astype(float)
        return eligible.reset_index(drop=True)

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
    result = {
        "input_audit": data.audit(source),
        "filter_stages": stages,
        "aggregation": aggregation,
        "eligibility": eligibility,
    }
    destination = args.output / "data_audit.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Audited {len(source)} rows; {len(eligible)} eligible youths. Report: {destination}")
