"""Leakage-safe multi-feature preprocessing for FL579 youth clustering.

Fixes the failure modes of naive multi-feature clustering on final-mart.csv:
1. Deduplicates strictly to one row per youth (fl579_youth_mart_id) before splitting.
2. Never drops ages 16-17 due to NULL Mendeley/Interruption columns.
3. Replaces MinMaxScaler on raw hours with LogWinsorScaler (upper-quantile cap + log1p + StandardScaler)
   so extreme 13-24h reporters do not crush 0-6h users or create a tiny outlier cluster.
4. Replaces 27 sparse one-hot country columns with leakage-free train-only smoothed
   country usage stats (country_mean_log_hours and youth hours_vs_country_delta).
5. Normalizes feature-block energy so correlated group summaries (parent, UKHLS) and
   categorical indicators (gender) enrich clusters without drowning behavioral usage.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


DEFAULT_CSV = Path(__file__).resolve().parents[3] / "data" / "final-mart.csv"
KEY = "fl579_youth_mart_id"
OUTCOME = "youth_perceived_impact_ordinal"

COLUMNS = [
    "final_mart_id", KEY, "fl579_youth_respondent_id", "age_years", "country",
    "gender_group", "youth_social_media_hours", "social_hours_band_start",
    OUTCOME, "parent_response_count", "parent_avg_total_screen_hours",
    "parent_avg_perceived_impact_ordinal", "ukhls_response_count",
    "ukhls_avg_loneliness_score", "ukhls_avg_ghq_caseness_score",
    "crt_performance_group", "mendeley_response_count", "mendeley_avg_crt_score",
    "mendeley_avg_rspan_score", "interruption_task_code",
    "interruption_paired_task_count", "interruption_participant_count",
    "interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta",
    "rt_first_tertile_seconds", "rt_second_tertile_seconds", "parent_matched",
    "ukhls_matched", "mendeley_matched", "interruption_matched",
]

AGE18_ONLY_COLUMNS = {
    "crt_performance_group", "mendeley_response_count", "mendeley_avg_crt_score",
    "mendeley_avg_rspan_score", "interruption_task_code", "interruption_paired_task_count",
    "interruption_participant_count", "interruption_avg_post_rt_seconds",
    "interruption_avg_accuracy_delta", "rt_first_tertile_seconds",
    "rt_second_tertile_seconds", "mendeley_matched", "interruption_matched",
}

FORBIDDEN_COLUMNS = {
    "final_mart_id", KEY, "fl579_youth_respondent_id", OUTCOME,
    "social_hours_band_start",
}

CONTEXT_NUMERIC = [
    "parent_avg_total_screen_hours",
    "parent_avg_perceived_impact_ordinal",
    "ukhls_avg_loneliness_score",
    "ukhls_avg_ghq_caseness_score",
]

FEATURE_MODES = ("pca_multifeature", "balanced_multifeature", "behavior_only")


class LogWinsorScaler(BaseEstimator, TransformerMixin):
    """Impute median, cap upper tail at training quantile, apply log1p, and standardize."""

    def __init__(self, upper_quantile: float = 0.98, lower_bound: float = 0.0):
        self.upper_quantile = upper_quantile
        self.lower_bound = lower_bound

    def fit(self, X, y=None):
        arr = np.asarray(X, dtype=float)
        if arr.ndim == 1:
            arr = arr.reshape(-1, 1)
        self.n_features_in_ = arr.shape[1]
        self.medians_ = np.nanmedian(arr, axis=0)
        self.medians_ = np.where(np.isnan(self.medians_), 0.0, self.medians_)
        filled = np.where(np.isnan(arr), self.medians_, arr)
        self.upper_caps_ = np.quantile(filled, self.upper_quantile, axis=0)
        logged = np.log1p(np.clip(filled, self.lower_bound, self.upper_caps_))
        self.means_ = logged.mean(axis=0)
        stds = logged.std(axis=0)
        self.stds_ = np.where(stds > 0, stds, 1.0)
        return self

    def transform(self, X):
        arr = np.asarray(X, dtype=float)
        if arr.ndim == 1:
            arr = arr.reshape(-1, 1)
        filled = np.where(np.isnan(arr), self.medians_, arr)
        logged = np.log1p(np.clip(filled, self.lower_bound, self.upper_caps_))
        return (logged - self.means_) / self.stds_


class CountryBehaviorEncoder(BaseEstimator, TransformerMixin):
    """Encode country without 27-col OHE explosion using train-only smoothed usage stats."""

    def __init__(self, smoothing: float = 20.0, upper_quantile: float = 0.98):
        self.smoothing = smoothing
        self.upper_quantile = upper_quantile

    def _clean(self, X):
        frame = pd.DataFrame(np.asarray(X, dtype=object), columns=["country", "hours"]).reset_index(drop=True)
        country = frame["country"].fillna("Unknown").astype(str).str.strip()
        country = country.where(country != "", "Unknown")
        hours = pd.to_numeric(frame["hours"], errors="coerce")
        return country, hours

    def fit(self, X, y=None):
        country, hours = self._clean(X)
        self.n_features_in_ = 2
        self.hours_median_ = float(hours.median()) if hours.notna().any() else 0.0
        filled = hours.fillna(self.hours_median_)
        self.upper_cap_ = float(np.quantile(filled, self.upper_quantile))
        log_h = np.log1p(np.clip(filled, 0.0, self.upper_cap_))
        self.global_mean_ = float(log_h.mean())
        stats = log_h.groupby(country).agg(["count", "mean"])
        smoothed = (
            (stats["count"] * stats["mean"] + self.smoothing * self.global_mean_)
            / (stats["count"] + self.smoothing)
        )
        self.country_map_ = smoothed.to_dict()
        raw = self._raw_pair(country, log_h)
        self.means_ = raw.mean(axis=0)
        stds = raw.std(axis=0)
        self.stds_ = np.where(stds > 0, stds, 1.0)
        return self

    def _raw_pair(self, country: pd.Series, log_h: pd.Series) -> np.ndarray:
        c_mean = country.map(self.country_map_).fillna(self.global_mean_).to_numpy(dtype=float)
        delta = log_h.to_numpy(dtype=float) - c_mean
        return np.column_stack([c_mean, delta])

    def transform(self, X):
        country, hours = self._clean(X)
        filled = hours.fillna(self.hours_median_)
        log_h = np.log1p(np.clip(filled, 0.0, self.upper_cap_))
        raw = self._raw_pair(country, log_h)
        return (raw - self.means_) / self.stds_


class BlockEnergyScaler(BaseEstimator, TransformerMixin):
    """Scale a feature block by weight / sqrt(n_cols) so multi-column blocks don't dominate."""

    def __init__(self, weight: float = 1.0, divide_by_sqrt_dim: bool = True):
        self.weight = weight
        self.divide_by_sqrt_dim = divide_by_sqrt_dim

    def fit(self, X, y=None):
        arr = np.asarray(X, dtype=float)
        self.n_features_in_ = arr.shape[1] if arr.ndim > 1 else 1
        return self

    def transform(self, X):
        arr = np.asarray(X, dtype=float)
        if arr.ndim == 1:
            arr = arr.reshape(-1, 1)
        scale = self.weight / np.sqrt(max(1, self.n_features_in_)) if self.divide_by_sqrt_dim else self.weight
        return arr * scale


def load_deduplicated_youth(path: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load final-mart.csv and deduplicate strictly to one row per distinct FL579 youth."""
    csv_path = Path(path)
    if not csv_path.is_file():
        raise FileNotFoundError(f"Final mart CSV not found: {csv_path}")
    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        first = next(csv.reader(handle), None)
    if first is None or len(first) != len(COLUMNS):
        raise ValueError(f"Expected {len(COLUMNS)} columns in {csv_path.name}; found {len(first) if first else 0}")

    has_header = first[0].strip().lower() == "final_mart_id"
    df = pd.read_csv(
        csv_path,
        header=0 if has_header else None,
        names=COLUMNS,
        na_values=["NULL", "null", ""],
        low_memory=False,
    )
    if df[KEY].isna().any():
        raise ValueError("Missing fl579_youth_mart_id in source CSV")

    youth_cols = ["age_years", "country", "gender_group", "youth_social_media_hours", OUTCOME]
    if df.groupby(KEY)[youth_cols].nunique(dropna=False).gt(1).any().any():
        raise ValueError("Repeated youth rows disagree on youth attributes or Q7")

    youth = df.drop_duplicates(KEY).copy().reset_index(drop=True)
    numeric_check = ["age_years", "youth_social_media_hours", OUTCOME, *CONTEXT_NUMERIC]
    for col in numeric_check:
        youth[col] = pd.to_numeric(youth[col], errors="coerce")

    if (youth["age_years"].notna() & ~youth["age_years"].between(16, 18)).any():
        raise ValueError("Unexpected age_years outside 16-18")
    if (youth["youth_social_media_hours"].notna() & ~youth["youth_social_media_hours"].between(0, 24)).any():
        raise ValueError("Unexpected youth_social_media_hours outside 0-24")

    return df, youth


def validate_requested_columns(columns: Iterable[str], allow_age18_only: bool = False) -> None:
    """Prevent accidental leakage of Q7, IDs, or age-18-only cross-study joins."""
    cols = set(columns)
    bad_forbidden = cols & FORBIDDEN_COLUMNS
    if bad_forbidden:
        raise ValueError(f"Excluded columns cannot be clustering features: {sorted(bad_forbidden)}")
    if not allow_age18_only and (cols & AGE18_ONLY_COLUMNS):
        raise ValueError(
            "Mendeley and Interruption columns only exist for age 18 and are NULL for ages 16-17. "
            f"Excluded to prevent age-18 collapse: {sorted(cols & AGE18_ONLY_COLUMNS)}"
        )


def build_feature_pipeline(mode: str = "pca_multifeature", available_context: list[str] | None = None, seed: int = 42) -> tuple[Pipeline, list[str]]:
    """Build an unfitted scikit-learn preprocessing Pipeline for the requested feature mode."""
    if mode not in FEATURE_MODES:
        raise ValueError(f"mode must be one of {FEATURE_MODES}; got {mode!r}")

    ctx_cols = list(available_context) if available_context is not None else list(CONTEXT_NUMERIC)

    if mode == "behavior_only":
        input_cols = ["youth_social_media_hours", "country", "age_years", "gender_group"]
        transformers = [
            ("hours", Pipeline([
                ("log_winsor", LogWinsorScaler(upper_quantile=0.98)),
                ("scale", BlockEnergyScaler(weight=1.6, divide_by_sqrt_dim=False)),
            ]), ["youth_social_media_hours"]),
            ("country_rel", Pipeline([
                ("encoder", CountryBehaviorEncoder(smoothing=20.0, upper_quantile=0.98)),
                ("scale", BlockEnergyScaler(weight=0.7, divide_by_sqrt_dim=True)),
            ]), ["country", "youth_social_media_hours"]),
            ("age", Pipeline([
                ("impute", SimpleImputer(strategy="median")),
                ("std", StandardScaler()),
                ("scale", BlockEnergyScaler(weight=0.5, divide_by_sqrt_dim=False)),
            ]), ["age_years"]),
            ("gender", Pipeline([
                ("impute", SimpleImputer(strategy="constant", fill_value="Unknown")),
                ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                ("scale", BlockEnergyScaler(weight=0.35, divide_by_sqrt_dim=True)),
            ]), ["gender_group"]),
        ]
        validate_requested_columns(input_cols)
        return Pipeline([("columns", ColumnTransformer(transformers))]), input_cols

    input_cols = ["youth_social_media_hours", "country", "age_years", "gender_group", *ctx_cols]
    validate_requested_columns(input_cols)

    transformers = [
        ("hours", Pipeline([
            ("log_winsor", LogWinsorScaler(upper_quantile=0.98)),
            ("scale", BlockEnergyScaler(weight=1.35, divide_by_sqrt_dim=False)),
        ]), ["youth_social_media_hours"]),
        ("country_rel", Pipeline([
            ("encoder", CountryBehaviorEncoder(smoothing=20.0, upper_quantile=0.98)),
            ("scale", BlockEnergyScaler(weight=0.85, divide_by_sqrt_dim=True)),
        ]), ["country", "youth_social_media_hours"]),
        ("age", Pipeline([
            ("impute", SimpleImputer(strategy="median")),
            ("std", StandardScaler()),
            ("scale", BlockEnergyScaler(weight=1.0, divide_by_sqrt_dim=False)),
        ]), ["age_years"]),
        ("gender", Pipeline([
            ("impute", SimpleImputer(strategy="constant", fill_value="Unknown")),
            ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
            ("scale", BlockEnergyScaler(weight=0.55, divide_by_sqrt_dim=True)),
        ]), ["gender_group"]),
    ]
    if ctx_cols:
        n_ctx_pcs = min(2, len(ctx_cols))
        transformers.append(("cross_study_ctx", Pipeline([
            ("impute", SimpleImputer(strategy="median")),
            ("std", StandardScaler()),
            ("pca", PCA(n_components=n_ctx_pcs, random_state=seed)),
            ("scale", BlockEnergyScaler(weight=0.65, divide_by_sqrt_dim=True)),
        ]), ctx_cols))

    steps = [("columns", ColumnTransformer(transformers))]
    if mode == "pca_multifeature":
        steps.append(("pca", PCA(n_components=2, random_state=seed)))

    return Pipeline(steps), input_cols
