"""Read-only schema validation and source audit for the current mart loader."""

from pathlib import Path
import hashlib
import pandas as pd

if __package__:
    from .config import FLAGS, KEY, TARGET
else:
    from config import FLAGS, KEY, TARGET


class FinalMartData:
    def __init__(self, path, columns):
        self.path = Path(path)
        self.columns = tuple(columns)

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




    @staticmethod
    def _number(value):
        return None if pd.isna(value) else float(value)

    @staticmethod
    def _counts(values):
        return {"missing" if pd.isna(k) else str(k): int(v) for k, v in values.value_counts(dropna=False).items()}
