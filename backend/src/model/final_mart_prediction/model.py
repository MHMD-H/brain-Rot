"""
Brain-Rot project - FINAL analysis (auto-detects final-mart.csv / final-mart22.csv)

Models (only the 4 requested models + Dummy majority reference):
    - K-Means (unsupervised youth profiling on usage + behavior, tested vs Q7)
    - Ordinal Logistic Regression (proportional-odds with analytical gradient)
    - Random Forest
    - XGBoost (falls back to sklearn HistGradientBoostingClassifier if unavailable)

Two studies:
    primary  all youths with a Q7 answer (~9,509) -> Low (1-2) vs High (3-5)
    extreme  extreme answers only (~1,985)        -> Positive (1) vs Negative (5)

Feature tiers:
    A_basic          age, gender, country, social-media hours
    B_individual     A + usage, activities, device/SM history, Q1/Q6/Q10/Q11 behaviors
    C_integrated     B + cross-study group summaries (parent, UKHLS, Mendeley, interruption)
    D_with_opinions  C + opinion questions (Q4, Q5, Q8, Q9, Q12, Q13) [sensitivity only]
"""

import argparse
import json
import os
import warnings
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import chi2_contingency
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    accuracy_score,
    adjusted_rand_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    mutual_info_score,
    roc_auc_score,
    silhouette_score,
)
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

try:
    from xgboost import XGBClassifier
    HAVE_XGB = True
except Exception:
    XGBClassifier = None
    HAVE_XGB = False

warnings.filterwarnings("ignore")
SEED = 42
KEY = "fl579_youth_mart_id"
TARGET_COL = "youth_perceived_impact_ordinal"
HEADLINE_TIER = "C_integrated"
TIER_ORDER = ["A_basic", "B_individual", "C_integrated", "D_with_opinions"]
ORDINAL_NAME = "Ordinal Logistic Regression"
GB_NAME = "XGBoost" if HAVE_XGB else "Gradient Boosting (sklearn)"
BASE_NAME = "Dummy (baseline)"

STUDIES = {
    "primary": {"title": "PRIMARY: all youths with a Q7 answer, Low (Q7 1-2) vs High (Q7 3-5)"},
    "extreme": {"title": "EXTREME GROUPS: Q7 = 1 (Very positive) vs Q7 = 5 (Very negative)"},
}

STRING_COLS = [
    "country", "gender_group", "language", "region_d4a",
    "crt_performance_group", "interruption_task_code",
]
VARYING_NUM = [
    "mendeley_response_count", "mendeley_avg_crt_score", "mendeley_avg_rspan_score",
    "interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta",
    "rt_first_tertile_seconds", "rt_second_tertile_seconds",
]
DROP_COLS = ["final_mart_id", "crt_performance_group", "interruption_task_code"]

# Multi-select questions stored as bitmasks (bit i = item i+1; last bit = exclusive "none / don't know")
MASKS = {
    "q1": ("q1_mask", 14),
    "q6b": ("q6b_mask", 10),
    "q10": ("q10_mask", 13),
    "q11": ("q11_mask", 11),
    "q13b": ("q13b_mask", 8),
}

BASIC_NUM = ["age_years", "youth_social_media_hours"]
BASIC_CAT = ["gender_group", "country"]

INDIV_NUM = [
    "d8_num", "d9_num", "dx1_start_age", "sd3_phone_age",
    "q2_1_hours", "q2_2_hours", "q2_1_band", "q2_2_band",
    "q3_1_hours", "q3_3_hours", "q3_4_hours", "q3_5_hours",
    "q3_1_band", "q3_3_band", "q3_4_band", "q3_5_band",
    "d3a_1_flag", "d3a_2_flag", "d3a_3_flag",
    "years_on_social_media", "years_with_phone", "screen_avg_hours",
    "social_share_of_screen", "other_activity_hours",
    "q3_total_hours", "weekend_minus_school_hours", "sm_share_of_activities",
    "q1_count", "q6b_count", "q10_count", "q11_count",
]
INDIV_CAT = ["q6a_code", "d7_code", "sd4_code", "d3c_code"]
INDIV_FLAGS_PREFIX = ["q1", "q6b", "q10", "q11"]

# Outcome-like parent_avg_perceived_impact_ordinal is strictly excluded per project rules
GROUP_NUM = [
    "parent_avg_total_screen_hours",
    "ukhls_avg_loneliness_score", "ukhls_avg_ghq_caseness_score",
    "mendeley_avg_crt_score", "mendeley_avg_rspan_score",
    "interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta",
    "parent_matched", "ukhls_matched", "mendeley_matched", "interruption_matched",
]

OPINION_CAT = (
    ["q4_1_code", "q4_2_code", "q5_code"]
    + [f"q8_{i}_code" for i in range(1, 6)]
    + [f"q9_{i}_code" for i in range(1, 8)]
    + [f"q12_{i}_code" for i in range(1, 5)]
    + ["q13a_code"]
)
OPINION_FLAGS_PREFIX = ["q13b"]

FORBIDDEN = {
    TARGET_COL, "fl579_youth_mart_id", "fl579_youth_respondent_id",
    "final_mart_id", "parent_avg_perceived_impact_ordinal",
}

SHORT_MEANING = {
    "q5_code": "Q5 impact of SCREENS on young people (same attitude as Q7)",
    "q4_1_code": "Q4 screen time too much/right",
    "q4_2_code": "Q4 social-media time too much/right",
    "q13a_code": "Q13a what would improve young people's wellbeing",
    "q6a_code": "Q6a main reason for using social media",
    "country": "country",
    "age_years": "age",
    "gender_group": "gender",
    "youth_social_media_hours": "social-media hours per day",
    "years_with_phone": "years since the youth got a smartphone",
}


def resolve_default_input() -> str:
    here = Path(__file__).resolve()
    candidates = [
        here.with_name("final-mart22.csv"),
        here.with_name("final-mart.csv"),
    ]
    for parent in here.parents:
        candidates.append(parent / "data" / "final-mart22.csv")
        candidates.append(parent / "data" / "final-mart.csv")
    candidates.extend([
        Path(r"C:\Users\Mohamed\Downloads\factor\final-mart22.csv"),
        Path(r"C:\Users\Mohamed\Downloads\factor\final-mart.csv"),
    ])
    for p in candidates:
        if p.is_file():
            return str(p)
    return str(candidates[-1])


# ---------------------------------------------------------------------------
# 0) Models: Ordinal Logistic Regression + Gradient Boosting (XGBoost / fallback)
# ---------------------------------------------------------------------------
class OrdinalLogistic(ClassifierMixin, BaseEstimator):
    """Regularized proportional-odds ordinal logistic model with exact analytical gradient."""

    def __init__(self, C=1.0, max_iter=500, class_weight=None, class_order=None):
        self.C = C
        self.max_iter = max_iter
        self.class_weight = class_weight
        self.class_order = class_order

    def fit(self, X, y):
        X = np.asarray(X, dtype=float)
        y_raw = np.asarray(y)
        if self.class_order is not None:
            self.classes_ = np.array(list(self.class_order), dtype=y_raw.dtype)
            rank_map = {c: i for i, c in enumerate(self.classes_)}
            y_idx = np.array([rank_map[v] for v in y_raw], dtype=int)
        else:
            self.classes_ = np.sort(np.unique(y_raw))
            y_idx = np.searchsorted(self.classes_, y_raw)

        k_classes = len(self.classes_)
        if X.ndim != 2 or not np.isfinite(X).all() or k_classes < 2:
            raise ValueError("Expected finite 2D features and at least two ordered classes")

        m, n = X.shape
        if self.class_weight == "balanced":
            counts = np.bincount(y_idx, minlength=k_classes)
            weights = m / (k_classes * np.maximum(counts, 1))
            sw = weights[y_idx]
        else:
            sw = np.ones(m, dtype=float)
        sw = sw / sw.mean()

        empirical = np.array([(y_idx <= k).mean() for k in range(k_classes - 1)])
        thresholds = np.log(np.clip(empirical, 1e-5, 1.0 - 1e-5) / np.clip(1.0 - empirical, 1e-5, 1.0))
        if k_classes == 2:
            start = np.r_[np.zeros(n), thresholds[0]]
        else:
            start = np.r_[np.zeros(n), thresholds[0], np.log(np.maximum(np.diff(thresholds), 1e-3))]

        rows = np.arange(m)

        def loss_and_grad(params):
            beta = params[:n]
            if k_classes == 2:
                cut = np.array([params[n]])
                deltas = None
            else:
                deltas = np.clip(params[n + 1:], -15.0, 15.0)
                cut = np.r_[params[n], params[n] + np.cumsum(np.exp(deltas))]

            logits = cut[None, :] - (X @ beta)[:, None]
            cum = expit(logits)
            probs = np.diff(np.c_[np.zeros(m), cum, np.ones(m)], axis=1)
            chosen_raw = probs[rows, y_idx]
            chosen = np.clip(chosen_raw, 1e-12, 1.0)

            nll = -np.mean(sw * np.log(chosen))
            reg = np.dot(beta, beta) / (2.0 * self.C * m)

            d_loss_dp = np.where(chosen_raw > 1e-12, -sw / (m * chosen), 0.0)
            d_cum = cum * (1.0 - cum)
            g_z = np.zeros_like(cum)
            for j in range(k_classes - 1):
                mask_upper = y_idx == j
                mask_lower = y_idx == (j + 1)
                if mask_upper.any():
                    g_z[mask_upper, j] += d_loss_dp[mask_upper] * d_cum[mask_upper, j]
                if mask_lower.any():
                    g_z[mask_lower, j] -= d_loss_dp[mask_lower] * d_cum[mask_lower, j]

            grad_beta = -(X.T @ g_z.sum(axis=1)) + beta / (self.C * m)
            grad_cut = g_z.sum(axis=0)
            if k_classes == 2:
                grad = np.r_[grad_beta, grad_cut[0]]
            else:
                grad_a0 = grad_cut.sum()
                suffix = np.cumsum(grad_cut[::-1])[::-1][1:]
                grad_deltas = np.exp(deltas) * suffix
                grad = np.r_[grad_beta, grad_a0, grad_deltas]
            return nll + reg, grad

        result = minimize(loss_and_grad, start, jac=True, method="L-BFGS-B", options={"maxiter": self.max_iter})
        if not result.success and not np.isfinite(result.fun):
            raise RuntimeError(f"Ordinal optimization failed: {result.message}")

        self.coef_ = result.x[:n]
        if k_classes == 2:
            self.thresholds_ = np.array([result.x[n]])
        else:
            self.thresholds_ = np.r_[result.x[n], result.x[n] + np.cumsum(np.exp(np.clip(result.x[n + 1:], -15.0, 15.0)))]
        self.converged_ = bool(result.success)
        return self

    def predict_proba(self, X):
        X = np.asarray(X, dtype=float)
        cumulative = expit(self.thresholds_[None, :] - (X @ self.coef_)[:, None])
        return np.diff(np.c_[np.zeros(len(X)), cumulative, np.ones(len(X))], axis=1)

    def predict(self, X):
        return self.classes_[self.predict_proba(X).argmax(axis=1)]


class GBClassifier(ClassifierMixin, BaseEstimator):
    """Binary gradient boosting using XGBoost (or sklearn fallback)."""

    def __init__(self, n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.85,
                 colsample_bytree=0.8, reg_lambda=1.0, min_child_weight=1, balanced=True, random_state=SEED):
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.subsample = subsample
        self.colsample_bytree = colsample_bytree
        self.reg_lambda = reg_lambda
        self.min_child_weight = min_child_weight
        self.balanced = balanced
        self.random_state = random_state

    def fit(self, X, y):
        y = np.asarray(y)
        self.classes_ = np.unique(y)
        if len(self.classes_) != 2:
            raise ValueError("GBClassifier supports exactly two classes")
        yb = (y == self.classes_[1]).astype(int)
        if HAVE_XGB:
            pos = max(int(yb.sum()), 1)
            spw = ((len(yb) - pos) / pos) if self.balanced else 1.0
            self.est_ = XGBClassifier(
                n_estimators=self.n_estimators, max_depth=self.max_depth, learning_rate=self.learning_rate,
                subsample=self.subsample, colsample_bytree=self.colsample_bytree, reg_lambda=self.reg_lambda,
                min_child_weight=self.min_child_weight, scale_pos_weight=spw,
                tree_method="hist", eval_metric="logloss", n_jobs=2, random_state=self.random_state)
        else:
            self.est_ = HistGradientBoostingClassifier(
                max_iter=self.n_estimators, max_depth=self.max_depth, learning_rate=self.learning_rate,
                l2_regularization=self.reg_lambda, min_samples_leaf=max(20, int(20 * self.min_child_weight)),
                class_weight="balanced" if self.balanced else None,
                early_stopping=True, n_iter_no_change=15, random_state=self.random_state)
        self.est_.fit(X, yb)
        return self

    def predict_proba(self, X):
        return self.est_.predict_proba(X)

    def predict(self, X):
        return self.classes_[(self.predict_proba(X)[:, 1] >= 0.5).astype(int)]


def probe_backend():
    global HAVE_XGB, GB_NAME
    if HAVE_XGB:
        try:
            rng = np.random.default_rng(0)
            GBClassifier(n_estimators=5).fit(rng.normal(size=(60, 4)), np.array(["a", "b"] * 30))
        except Exception as e:
            print(f"   (XGBoost unavailable: {type(e).__name__}; using sklearn gradient boosting)")
            HAVE_XGB = False
    GB_NAME = "XGBoost" if HAVE_XGB else "Gradient Boosting (sklearn)"
    print(f"   gradient-boosting backend: {GB_NAME}")


def model_order():
    return [BASE_NAME, ORDINAL_NAME, "Random Forest", GB_NAME]


# ---------------------------------------------------------------------------
# 1) Load + one row per youth + feature engineering
# ---------------------------------------------------------------------------
def load_raw(path):
    df = pd.read_csv(path, na_values=["NULL", "null", ""], encoding="utf-8-sig", low_memory=False)
    if KEY not in df.columns:
        raise ValueError(f"Column '{KEY}' not found in {path}")
    for c in df.columns:
        if c not in STRING_COLS:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def decode_mask(series, n_bits, prefix):
    arr = series.to_numpy(dtype="float64")
    ok = ~np.isnan(arr)
    ints = np.where(ok, arr, 0).astype("int64")
    bits = (ints[:, None] >> np.arange(n_bits)) & 1
    out = pd.DataFrame(
        bits.astype("float64"),
        index=series.index,
        columns=[f"{prefix}_b{i + 1:02d}" for i in range(n_bits)],
    )
    out[~ok] = np.nan
    return out


def one_row_per_youth(raw):
    """Collapse repeated matched-scenario rows cleanly to one row per youth."""
    youth_fields = [c for c in ("age_years", "country", "gender_group", "youth_social_media_hours", TARGET_COL) if c in raw.columns]
    conflicts = raw.groupby(KEY)[youth_fields].nunique(dropna=False).gt(1).any()
    if conflicts.any():
        raise ValueError(f"Conflicting youth attributes across source rows: {list(conflicts[conflicts].index)}")

    g = raw.groupby(KEY, sort=True)
    varying = [c for c in VARYING_NUM if c in raw.columns]
    base_cols = [c for c in raw.columns if c not in varying + DROP_COLS + [KEY]]
    youth = g[base_cols].first().reset_index()

    # Average Mendeley over distinct CRT tiers and Interruption over distinct tier x task pairs
    mendeley_cols = [c for c in ("mendeley_response_count", "mendeley_avg_crt_score", "mendeley_avg_rspan_score") if c in raw.columns]
    if mendeley_cols and "crt_performance_group" in raw.columns:
        sub = raw.dropna(subset=["crt_performance_group"])[[KEY, "crt_performance_group", *mendeley_cols]].drop_duplicates()
        means = sub.groupby(KEY)[mendeley_cols].mean()
        for c in mendeley_cols:
            youth[c] = youth[KEY].map(means[c])

    inter_cols = [c for c in ("interruption_avg_post_rt_seconds", "interruption_avg_accuracy_delta",
                              "rt_first_tertile_seconds", "rt_second_tertile_seconds") if c in raw.columns]
    if inter_cols and {"crt_performance_group", "interruption_task_code"}.issubset(raw.columns):
        sub = raw.dropna(subset=["crt_performance_group", "interruption_task_code"])[
            [KEY, "crt_performance_group", "interruption_task_code", *inter_cols]
        ].drop_duplicates()
        means = sub.groupby(KEY)[inter_cols].mean()
        for c in inter_cols:
            youth[c] = youth[KEY].map(means[c])

    assert youth[KEY].is_unique
    return youth


def add_features(y):
    y = y.copy()
    hour_cols = list(dict.fromkeys([c for c in y.columns if c.endswith("_hours")] + ["youth_social_media_hours"]))
    for c in hour_cols:
        y[c] = y[c].clip(0, 24)
    y["d8_num"] = y["d8_num"].clip(1, 15)
    y["d9_num"] = y["d9_num"].clip(0, 15)

    y["years_on_social_media"] = (y["age_years"] - y["dx1_start_age"]).clip(0, 10)
    y["years_with_phone"] = (y["age_years"] - y["sd3_phone_age"]).clip(0, 10)
    y["screen_avg_hours"] = (5 * y["q2_1_hours"] + 2 * y["q2_2_hours"]) / 7
    ratio = y["youth_social_media_hours"] / y["screen_avg_hours"].where(y["screen_avg_hours"] > 0)
    y["social_share_of_screen"] = ratio.clip(0, 3)
    y["other_activity_hours"] = y[["q3_1_hours", "q3_3_hours", "q3_4_hours", "q3_5_hours"]].sum(axis=1, min_count=1)
    y["q3_total_hours"] = y[["q3_1_hours", "q3_3_hours", "q3_4_hours", "q3_5_hours", "youth_social_media_hours"]].sum(axis=1, min_count=1)
    y["weekend_minus_school_hours"] = y["q2_2_hours"] - y["q2_1_hours"]
    y["sm_share_of_activities"] = (
        y["youth_social_media_hours"] / y["q3_total_hours"].where(y["q3_total_hours"] > 0)
    ).clip(0, 1)

    for prefix, (col, n) in MASKS.items():
        flags = decode_mask(y[col], n, prefix)
        y = pd.concat([y, flags], axis=1)

    # Exclude the last bit ("none / don't know") when counting selected items
    for p, (_, n_bits) in MASKS.items():
        if p in ("q1", "q6b", "q10", "q11"):
            cols = [f"{p}_b{i + 1:02d}" for i in range(n_bits - 1)]
            y[f"{p}_count"] = y[cols].sum(axis=1, min_count=1)

    for c in INDIV_CAT + OPINION_CAT + BASIC_CAT:
        if pd.api.types.is_numeric_dtype(y[c]):
            y[c] = y[c].map(lambda v: "NA" if pd.isna(v) else (str(int(v)) if float(v).is_integer() else str(v)))
        else:
            y[c] = y[c].astype(object).where(y[c].notna(), "NA").astype(str)
    return y


def flag_cols(df, prefixes):
    return [c for c in df.columns if any(c.startswith(p + "_b") for p in prefixes)]


def tier_features(df):
    indiv_flags = flag_cols(df, INDIV_FLAGS_PREFIX)
    opinion_flags = flag_cols(df, OPINION_FLAGS_PREFIX)
    tiers = {
        "A_basic": (BASIC_NUM, BASIC_CAT),
        "B_individual": (BASIC_NUM + INDIV_NUM + indiv_flags, BASIC_CAT + INDIV_CAT),
    }
    tiers["C_integrated"] = (tiers["B_individual"][0] + GROUP_NUM, tiers["B_individual"][1])
    tiers["D_with_opinions"] = (tiers["C_integrated"][0] + opinion_flags, tiers["C_integrated"][1] + OPINION_CAT)
    for name, (num, cat) in tiers.items():
        used = set(num) | set(cat)
        assert not (used & FORBIDDEN), f"LEAKAGE: forbidden column in tier {name}: {used & FORBIDDEN}"
        missing = used - set(df.columns)
        assert not missing, f"Missing columns for tier {name}: {sorted(missing)}"
    return tiers


def prepare_study(youth, study):
    lab = youth.dropna(subset=[TARGET_COL]).copy()
    if study == "extreme":
        lab = lab[lab[TARGET_COL].isin([1, 5])].copy()
        lab["target"] = lab[TARGET_COL].map({1: "Positive", 5: "Negative"})
        order = ["Positive", "Negative"]
    else:
        lab["target"] = np.where(lab[TARGET_COL] >= 3, "High", "Low")
        order = ["Low", "High"]
    return lab, order


# ---------------------------------------------------------------------------
# 2) Leakage audit (TRAIN only)
# ---------------------------------------------------------------------------
def leakage_audit(train, y_bin, tiers, out_dir):
    tier_of = {}
    for name in TIER_ORDER:
        num, cat = tiers[name]
        for c in num + cat:
            tier_of.setdefault(c, name)
    h = mutual_info_score(y_bin, y_bin)
    rows = []
    for c, tier in tier_of.items():
        x = train[c]
        if pd.api.types.is_numeric_dtype(x) and x.nunique() >= 12:
            xs = pd.qcut(x, 10, labels=False, duplicates="drop")
        else:
            xs = x
        xs = pd.Series(xs).astype(object).where(pd.Series(xs).notna().values, "NA").astype(str).values
        rows.append({
            "column": c,
            "first_tier": tier,
            "norm_mutual_info": mutual_info_score(xs, y_bin) / h,
            "meaning": SHORT_MEANING.get(c, ""),
        })
    a = pd.DataFrame(rows).sort_values("norm_mutual_info", ascending=False).reset_index(drop=True)
    a["used_in_main_model"] = a["first_tier"].isin(["A_basic", "B_individual", "C_integrated"])
    a.to_csv(os.path.join(out_dir, "leakage_audit.csv"), index=False)

    top = a.head(14).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(top["column"], top["norm_mutual_info"], color=["#3b82f6" if u else "#ef4444" for u in top["used_in_main_model"]])
    ax.set_xlabel("Information shared with Q7 (normalised mutual information, TRAIN only)")
    ax.set_title("Leakage audit: blue = used in main model, red = opinion item (excluded)", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "leakage_audit.png"), dpi=150)
    plt.close(fig)
    return a


# ---------------------------------------------------------------------------
# 3) Supervised Models (Dummy baseline + Ordinal Logistic + Random Forest + XGBoost)
# ---------------------------------------------------------------------------
def preprocessor(num_cols, cat_cols, scale):
    num_steps = [("imp", SimpleImputer(strategy="median", add_indicator=True))]
    if scale:
        num_steps.append(("sc", StandardScaler()))
    parts = [("num", Pipeline(num_steps), num_cols)]
    if cat_cols:
        parts.append((
            "cat",
            Pipeline([
                ("imp", SimpleImputer(strategy="constant", fill_value="NA")),
                ("oh", OneHotEncoder(handle_unknown="ignore", min_frequency=25, sparse_output=False)),
            ]),
            cat_cols,
        ))
    return ColumnTransformer(parts, remainder="drop")


def model_specs(num_cols, cat_cols, order, quick):
    return {
        BASE_NAME: (Pipeline([("pre", preprocessor(num_cols, cat_cols, True)), ("m", DummyClassifier(strategy="prior"))]), {}),
        ORDINAL_NAME: (
            Pipeline([
                ("pre", preprocessor(num_cols, cat_cols, True)),
                ("m", OrdinalLogistic(max_iter=500, class_order=order)),
            ]),
            {"m__C": [0.01, 0.05, 0.1, 0.5, 1.0], "m__class_weight": [None, "balanced"]},
        ),
        "Random Forest": (
            Pipeline([
                ("pre", preprocessor(num_cols, cat_cols, False)),
                ("m", RandomForestClassifier(n_estimators=120 if quick else 220, random_state=SEED, n_jobs=-1)),
            ]),
            {
                "m__max_depth": [6, 10, 16, None],
                "m__min_samples_leaf": [5, 10, 25],
                "m__max_features": ["sqrt", 0.3],
                "m__class_weight": [None, "balanced_subsample"],
            },
        ),
        GB_NAME: (
            Pipeline([("pre", preprocessor(num_cols, cat_cols, False)), ("m", GBClassifier())]),
            {
                "m__n_estimators": [150, 300],
                "m__max_depth": [2, 3, 4],
                "m__learning_rate": [0.03, 0.06],
                "m__min_child_weight": [1, 3, 5],
                "m__reg_lambda": [1.0, 5.0],
                "m__balanced": [True, False],
            },
        ),
    }


def metrics(y_true, y_pred, order, proba=None):
    idx = {l: i for i, l in enumerate(order)}
    t = np.array([idx[v] for v in y_true])
    p = np.array([idx[v] for v in y_pred])
    m = {
        "accuracy": accuracy_score(t, p),
        "balanced_accuracy": balanced_accuracy_score(t, p),
        "macro_f1": f1_score(t, p, average="macro"),
        "roc_auc": np.nan,
    }
    if proba is not None:
        m["roc_auc"] = roc_auc_score(t, proba)
    return m


def run_tier(tier, num_cols, cat_cols, train, test, order, sdir, quick, n_iter, folds):
    cols = num_cols + cat_cols
    Xtr, Xte = train[cols], test[cols]
    ytr, yte = train["target"], test["target"]
    cv = StratifiedKFold(n_splits=folds, shuffle=True, random_state=SEED)
    rows, fitted = [], {}
    preds = pd.DataFrame({"youth_id": test[KEY].values, "y_true": yte.values})

    for name, (pipe, grid) in model_specs(num_cols, cat_cols, order, quick).items():
        if grid:
            n_combo = int(np.prod([len(v) for v in grid.values()]))
            s = RandomizedSearchCV(pipe, grid, n_iter=min(n_iter, n_combo), scoring="f1_macro", cv=cv,
                                   random_state=SEED, n_jobs=1, refit=True)
            s.fit(Xtr, ytr)
            best, cv_score, params = s.best_estimator_, s.best_score_, s.best_params_
        else:
            best, cv_score, params = pipe.fit(Xtr, ytr), np.nan, {}

        proba = best.predict_proba(Xte)[:, list(best.classes_).index(order[1])]
        pred = best.predict(Xte)
        preds[f"proba__{name}"], preds[f"pred__{name}"] = proba, pred
        m = metrics(yte, pred, order, proba)
        m.update({
            "tier": tier, "model": name, "cv_macro_f1_train": cv_score, "n_features_raw": len(cols),
            "best_params": json.dumps(params, default=str), "is_single_model": name != BASE_NAME,
        })
        rows.append(m)
        fitted[name] = best
        print(f"  [{tier}] {name:<28} acc={m['accuracy']:.3f} macroF1={m['macro_f1']:.3f} "
              f"AUC={m['roc_auc']:.3f}  (cv macroF1={cv_score:.3f})", flush=True)

    res = pd.DataFrame(rows)
    singles = res[res["model"].isin([ORDINAL_NAME, "Random Forest", GB_NAME])]
    best_name = singles.sort_values("cv_macro_f1_train", ascending=False).iloc[0]["model"]
    res["best_by_cv"] = res["model"] == best_name
    res.to_csv(os.path.join(sdir, f"tier_{tier}_results.csv"), index=False)
    preds.to_csv(os.path.join(sdir, f"tier_{tier}_preds.csv"), index=False)
    joblib.dump(fitted[best_name], os.path.join(sdir, f"best_model_{tier}.joblib"))

    r = permutation_importance(fitted[best_name], Xte, yte, scoring="f1_macro",
                               n_repeats=3 if quick else 5, random_state=SEED, n_jobs=1)
    imp = (
        pd.DataFrame({"feature": cols, "importance_mean": r.importances_mean, "importance_std": r.importances_std})
        .sort_values("importance_mean", ascending=False)
        .reset_index(drop=True)
    )
    imp.to_csv(os.path.join(sdir, f"feature_importance_{tier}.csv"), index=False)
    return best_name


def sanity_check_shuffled(num_cols, cat_cols, train, test, order, sdir):
    """Training on SHUFFLED labels must collapse to chance (AUC ~ 0.5)."""
    rng = np.random.default_rng(SEED)
    cols = num_cols + cat_cols
    y_shuf = rng.permutation(train["target"].values)
    out = {}
    for name, m, scale in [
        (ORDINAL_NAME, OrdinalLogistic(C=0.1, max_iter=300, class_weight="balanced", class_order=order), True),
        (GB_NAME, GBClassifier(n_estimators=100), False),
    ]:
        pipe = Pipeline([("pre", preprocessor(num_cols, cat_cols, scale)), ("m", m)]).fit(train[cols], y_shuf)
        proba = pipe.predict_proba(test[cols])[:, list(pipe.classes_).index(order[1])]
        pred = pipe.predict(test[cols])
        out[name] = {k: float(v) for k, v in metrics(test["target"], pred, order, proba).items()}
        print(f"   shuffled-label test | {name:<28} acc={out[name]['accuracy']:.3f} AUC={out[name]['roc_auc']:.3f} (must be ~0.5)")
    with open(os.path.join(sdir, "sanity_check_shuffled_labels.json"), "w") as f:
        json.dump(out, f, indent=2)


# ---------------------------------------------------------------------------
# 4) Aggregation: confidence intervals & plots
# ---------------------------------------------------------------------------
def _macro_f1_fast(t, p, k):
    cm = np.bincount(t * k + p, minlength=k * k).reshape(k, k)
    tp = np.diag(cm).astype(float)
    prec = tp / np.maximum(cm.sum(axis=0), 1)
    rec = tp / np.maximum(cm.sum(axis=1), 1)
    f1 = np.where(prec + rec > 0, 2 * prec * rec / np.maximum(prec + rec, 1e-12), 0.0)
    return f1.mean()


def bootstrap_ci(y_true, pred, proba, order, n_boot=500):
    rng = np.random.default_rng(SEED)
    idx = {l: i for i, l in enumerate(order)}
    t = np.array([idx[v] for v in y_true])
    p = np.array([idx[v] for v in pred])
    k, n = len(order), len(t)
    acc, f1, auc = [], [], []
    for _ in range(n_boot):
        i = rng.integers(0, n, n)
        acc.append(float((t[i] == p[i]).mean()))
        f1.append(float(_macro_f1_fast(t[i], p[i], k)))
        if proba is not None and 0 < t[i].sum() < n:
            auc.append(roc_auc_score(t[i], proba[i]))
    ci = lambda v: (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))) if len(v) else (np.nan, np.nan)
    return {"accuracy_ci": ci(acc), "macro_f1_ci": ci(f1), "roc_auc_ci": ci(auc)}


def plot_confusion(y_true, y_pred, order, title, path):
    cm = confusion_matrix(y_true, y_pred, labels=order)
    pct = cm / cm.sum(axis=1, keepdims=True)
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    im = ax.imshow(pct, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(order)), order)
    ax.set_yticks(range(len(order)), order)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title(title, fontsize=10)
    for i in range(len(order)):
        for j in range(len(order)):
            ax.text(j, i, f"{cm[i, j]}\n{pct[i, j]:.0%}", ha="center", va="center",
                    color="white" if pct[i, j] > 0.5 else "black", fontsize=8)
    fig.colorbar(im, ax=ax, fraction=0.046)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def aggregate_study(sdir, order):
    res_all = []
    for tier in TIER_ORDER:
        rp, pp = os.path.join(sdir, f"tier_{tier}_results.csv"), os.path.join(sdir, f"tier_{tier}_preds.csv")
        if not (os.path.exists(rp) and os.path.exists(pp)):
            continue
        res, preds = pd.read_csv(rp), pd.read_csv(pp)
        for c in [c for c in preds.columns if c == "y_true" or c.startswith("pred__")]:
            preds[c] = preds[c].astype(str)
        for i, r in res.iterrows():
            ci = bootstrap_ci(preds["y_true"].values, preds[f"pred__{r['model']}"].values,
                              preds[f"proba__{r['model']}"].values, order)
            for k, v in ci.items():
                res.loc[i, k + "_low"], res.loc[i, k + "_high"] = v
        res_all.append(res)
        best = res[res["best_by_cv"]].iloc[0]["model"]
        plot_confusion(preds["y_true"], preds[f"pred__{best}"], order, f"{tier}: {best}",
                       os.path.join(sdir, f"confusion_{tier}.png"))
        imp = pd.read_csv(os.path.join(sdir, f"feature_importance_{tier}.csv")).head(12).iloc[::-1]
        fig, ax = plt.subplots(figsize=(7.5, 4.8))
        ax.barh(imp["feature"], imp["importance_mean"], xerr=imp["importance_std"], color="#3b82f6")
        ax.set_title(f"Permutation importance - {tier} ({best})", fontsize=10)
        ax.set_xlabel("Drop in macro-F1 when shuffled (test set)")
        fig.tight_layout()
        fig.savefig(os.path.join(sdir, f"importance_{tier}.png"), dpi=150)
        plt.close(fig)

    if not res_all:
        raise RuntimeError(f"No tier results found in {sdir}")
    allres = pd.concat(res_all, ignore_index=True)
    allres.to_csv(os.path.join(sdir, "model_comparison.csv"), index=False)

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.4))
    for ax, metric in zip(axes, ["roc_auc", "macro_f1"]):
        piv = allres.pivot(index="model", columns="tier", values=metric).reindex(model_order())
        piv = piv[[t for t in TIER_ORDER if t in piv.columns]]
        piv.plot.bar(ax=ax, rot=15)
        ax.set_title(metric)
        ax.set_xlabel("")
        ax.grid(axis="y", alpha=0.3)
        ax.set_ylim(0.3, min(1.0, float(piv.max().max()) + 0.05))
        ax.tick_params(axis="x", labelsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(sdir, "model_comparison.png"), dpi=150)
    plt.close(fig)
    return allres


# ---------------------------------------------------------------------------
# 5) K-Means: unsupervised youth profiles from USAGE + BEHAVIOR (no Q7 inside)
# ---------------------------------------------------------------------------
def run_kmeans(youth, out_dir):
    usage = ["youth_social_media_hours", "q3_1_hours", "q3_3_hours", "q3_4_hours", "q3_5_hours", "q2_1_hours", "q2_2_hours"]
    other_num = ["years_with_phone", "years_on_social_media"]
    flags = (
        [f"q6b_b{i:02d}" for i in range(1, 10)]
        + [f"q10_b{i:02d}" for i in range(1, 13)]
        + [f"q11_b{i:02d}" for i in range(1, 11)]
    )
    df = youth.dropna(subset=["youth_social_media_hours"]).copy()
    X = df[usage + other_num + flags].copy()
    X[usage] = X[usage].clip(0, 16).apply(np.log1p)

    pre = Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())])
    Zs = pre.fit_transform(X)
    pca = PCA(n_components=10, random_state=SEED)
    Z = pca.fit_transform(Zs)

    rows = []
    for k in range(3, 8):
        km = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(Z)
        sil = silhouette_score(Z, km.labels_, sample_size=min(5000, len(Z)), random_state=SEED)
        rows.append({"k": k, "silhouette": sil, "inertia": km.inertia_})
    sc = pd.DataFrame(rows)
    best_k = int(sc.loc[sc["silhouette"].idxmax(), "k"])

    km = KMeans(n_clusters=best_k, n_init=20, random_state=SEED).fit(Z)
    km2 = KMeans(n_clusters=best_k, n_init=20, random_state=SEED + 1).fit(Z)
    stability = float(adjusted_rand_score(km.labels_, km2.labels_))

    df["cluster"] = km.labels_
    df["high_impact"] = (df[TARGET_COL] >= 3).astype(float).where(df[TARGET_COL].notna())

    prof = df.groupby("cluster").agg(
        youths=(KEY, "count"),
        social_media_h=("youth_social_media_hours", "mean"),
        school_h=("q3_1_hours", "mean"),
        messaging_h=("q3_3_hours", "mean"),
        video_h=("q3_4_hours", "mean"),
        gaming_h=("q3_5_hours", "mean"),
        screen_weekday_h=("q2_1_hours", "mean"),
        years_with_phone=("years_with_phone", "mean"),
        age=("age_years", "mean"),
        mean_Q7=(TARGET_COL, "mean"),
        pct_high_impact=("high_impact", "mean"),
        n_with_Q7=("high_impact", "count"),
    ).round(3)
    prof["share"] = (prof["youths"] / prof["youths"].sum()).round(3)
    prof.to_csv(os.path.join(out_dir, "kmeans_cluster_profiles.csv"))
    sc.to_csv(os.path.join(out_dir, "kmeans_k_selection.csv"), index=False)

    zdf = pd.DataFrame(Zs, columns=X.columns, index=df.index)
    zdf["cluster"] = df["cluster"]
    zm = zdf.groupby("cluster").mean()
    top_rows = []
    for c in zm.index:
        t = zm.loc[c].reindex(zm.loc[c].abs().sort_values(ascending=False).index).head(6)
        top_rows.append({"cluster": c, "distinguishing_features (z-score)": "; ".join(f"{k}={v:+.2f}" for k, v in t.items())})
    pd.DataFrame(top_rows).to_csv(os.path.join(out_dir, "kmeans_cluster_top_features.csv"), index=False)

    known = df.dropna(subset=["high_impact"])
    table = pd.crosstab(known["cluster"], known["high_impact"])
    chi2, pval, _, _ = chi2_contingency(table)
    cramers_v = float(np.sqrt(chi2 / (table.values.sum() * (min(table.shape) - 1))))

    fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
    ax[0].plot(sc["k"], sc["silhouette"], marker="o")
    ax[0].axvline(best_k, color="red", ls="--", label=f"chosen K={best_k}")
    ax[0].set_title("Silhouette by K")
    ax[0].legend()

    p = prof["pct_high_impact"].values
    se = 1.96 * np.sqrt(p * (1 - p) / prof["n_with_Q7"].values)
    ax[1].bar([f"C{i}" for i in prof.index], p, yerr=se, color="#3b82f6", capsize=4)
    ax[1].axhline(known["high_impact"].mean(), color="red", ls="--", label="overall")
    ax[1].set_ylim(0, 1)
    ax[1].set_title(f"Share with HIGH impact (Q7 >= 3)\nchi2 p={pval:.3g}, Cramer's V={cramers_v:.2f}", fontsize=9)
    ax[1].legend()

    cols = ["social_media_h", "school_h", "messaging_h", "video_h", "gaming_h", "screen_weekday_h", "years_with_phone"]
    z = prof[cols].apply(lambda c: (c - c.mean()) / (c.std() if c.std() > 0 else 1))
    im = ax[2].imshow(z.values, cmap="coolwarm", aspect="auto", vmin=-2, vmax=2)
    ax[2].set_xticks(range(len(cols)), cols, rotation=35, ha="right", fontsize=8)
    ax[2].set_yticks(range(len(z)), [f"C{i} (n={prof.loc[i, 'youths']})" for i in z.index])
    ax[2].set_title("Usage profile of each cluster (relative)")
    fig.colorbar(im, ax=ax[2], fraction=0.046)
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "kmeans_clusters.png"), dpi=150)
    plt.close(fig)

    joblib.dump({"pre": pre, "pca": pca, "kmeans": km, "features": list(X.columns)}, os.path.join(out_dir, "kmeans_pipeline.joblib"))
    info = {
        "k": best_k,
        "silhouette": float(sc.loc[sc["k"] == best_k, "silhouette"].iloc[0]),
        "stability_ari": stability,
        "chi2_p": float(pval),
        "cramers_v": cramers_v,
        "overall_pct_high": float(known["high_impact"].mean()),
    }
    return info, prof


# ---------------------------------------------------------------------------
# 6) Organized Markdown Report
# ---------------------------------------------------------------------------
def _fmt_row(r):
    return (
        f"{r['accuracy']:.2%} [{r['accuracy_ci_low']:.3f}, {r['accuracy_ci_high']:.3f}] | "
        f"{r['roc_auc']:.3f} [{r['roc_auc_ci_low']:.3f}, {r['roc_auc_ci_high']:.3f}] | "
        f"{r['macro_f1']:.3f}"
    )


def _has_tabulate():
    try:
        import tabulate  # noqa: F401
        return True
    except Exception:
        return False


def build_summary(out_dir, study_results, metas, kinfo, prof, shuf_checks):
    L = [
        "# Brain-Rot Final Analysis Report",
        "",
        "All supervised metrics are evaluated once on a strictly held-out youth-disjoint test set. "
        "Brackets report 95% bootstrap confidence intervals. Models are **K-Means**, **Ordinal Logistic Regression**, "
        "**Random Forest**, and **XGBoost** (+ majority-class Dummy baseline). Results represent predictive associations, not causation.",
        "",
    ]

    for study, res in study_results.items():
        meta = metas[study]
        base = res[(res["model"] == BASE_NAME) & (res["tier"] == HEADLINE_TIER)].iloc[0]
        L += [
            f"## {STUDIES[study]['title']}",
            "",
            f"- **Cohort:** train = `{meta['train']:,}` youths, test = `{meta['test']:,}` youths (no shared youth IDs)",
            f"- **Class support:** {meta['class_counts']}",
            f"- **Dummy majority-class baseline:** Accuracy = **{base['accuracy']:.2%}**, AUC = `0.500`",
            "",
            "### Best Model per Feature Tier (Selected by Train CV Macro-F1)",
            "",
            "| Tier | Selected Model | Accuracy [95% CI] | ROC-AUC [95% CI] | Macro-F1 |",
            "| --- | --- | --- | --- | ---: |",
        ]
        for tier in TIER_ORDER:
            sub = res[res["tier"] == tier]
            if sub.empty:
                continue
            best = sub[sub["best_by_cv"]].iloc[0]
            L.append(f"| `{tier}` | {best['model']} | {_fmt_row(best)} |")

        L += [
            "",
            "### All Models Across Tiers",
            "",
            "| Tier | Model | Accuracy [95% CI] | ROC-AUC [95% CI] | Macro-F1 |",
            "| --- | --- | --- | --- | ---: |",
        ]
        ordered = res.copy()
        ordered["tier"] = pd.Categorical(ordered["tier"], TIER_ORDER, ordered=True)
        ordered["model"] = pd.Categorical(ordered["model"], model_order(), ordered=True)
        for _, r in ordered.sort_values(["tier", "model"]).iterrows():
            if r["model"] == BASE_NAME:
                continue
            tag = " *(CV best)*" if r["best_by_cv"] else ""
            L.append(f"| `{r['tier']}` | {r['model']}{tag} | {_fmt_row(r)} |")

        main = res[res["tier"] == HEADLINE_TIER]
        if not main.empty:
            mb = main[main["best_by_cv"]].iloc[0]
            gain = mb["accuracy"] - base["accuracy"]
            L += [
                "",
                f"**Main behavioral model (`{HEADLINE_TIER}`, {mb['model']}):** "
                f"Accuracy **{mb['accuracy']:.2%}** vs baseline `{base['accuracy']:.2%}` (`{gain:+.2%}`), "
                f"ROC-AUC **{mb['roc_auc']:.3f}**, Macro-F1 **{mb['macro_f1']:.3f}**.",
            ]

        d = res[(res["tier"] == "D_with_opinions") & (res["best_by_cv"])]
        if not d.empty:
            L += [
                f"**Sensitivity (`D_with_opinions`, {d.iloc[0]['model']}):** "
                f"adding attitude/opinion questions (`Q4, Q5, Q8, Q9, Q12, Q13`) reaches **{d.iloc[0]['accuracy']:.2%}** "
                f"(ROC-AUC **{d.iloc[0]['roc_auc']:.3f}**); treated strictly as sensitivity rather than usage evidence.",
            ]

        shuf = shuf_checks.get(study)
        if shuf:
            shuf_str = ", ".join(f"{k}: Acc={v['accuracy']:.3f}, AUC={v['roc_auc']:.3f}" for k, v in shuf.items())
            L.append(f"- **Shuffled-label sanity check (`{HEADLINE_TIER}`):** {shuf_str}")
        L.append("")

    if kinfo:
        L += [
            "## Unsupervised K-Means Youth Profiles (Usage + Behavior Only, Q7 Excluded)",
            "",
            f"- **Selected K:** `{kinfo['k']}` (Silhouette = `{kinfo['silhouette']:.3f}`, Seed Stability ARI = `{kinfo['stability_ari']:.3f}`)",
            f"- **Association with Q7 (`>= 3` high perceived impact):** overall `{kinfo['overall_pct_high']:.1%}`, "
            f"Chi-square `p = {kinfo['chi2_p']:.3g}`, Cramér's V = `{kinfo['cramers_v']:.3f}`",
            "",
            prof.to_markdown() if hasattr(prof, "to_markdown") and _has_tabulate() else prof.to_string(),
            "",
        ]

    L += [
        "## Methodological Safeguards & Limitations",
        "",
        "- One row per youth (`fl579_youth_mart_id`), with verified train/test respondent separation.",
        "- `parent_avg_perceived_impact_ordinal`, IDs, and Q7 derivatives are strictly excluded.",
        "- Multi-select item counts (`q1_count`, `q6b_count`, `q10_count`, `q11_count`) exclude the exclusive 'None / Don't know' bit.",
        "- Cross-sectional self-reported data: associations only, not causation.",
        "- Parent, UKHLS, Mendeley, and experiment measures are group-level summaries, not individual youth measurements.",
        "- Extreme study (`1` vs `5`) characterizes polarized responders and has a ~73.8% majority baseline.",
        "",
    ]
    with open(os.path.join(out_dir, "RESULTS_SUMMARY.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


# ---------------------------------------------------------------------------
# 7) Main
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", default=resolve_default_input())
    ap.add_argument("--out", default=str(Path(__file__).resolve().with_name("output_final")))
    ap.add_argument("--study", choices=["primary", "extreme", "both"], default="both")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--tiers", default=",".join(TIER_ORDER))
    ap.add_argument("--aggregate-only", action="store_true")
    ap.add_argument("--no-aggregate", action="store_true")
    ap.add_argument("--skip-kmeans", action="store_true")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    n_iter, folds = (4, 3) if args.quick else (6, 5)
    studies = ["primary", "extreme"] if args.study == "both" else [args.study]
    tiers_order = [t.strip() for t in args.tiers.split(",") if t.strip()]
    bad = [t for t in tiers_order if t not in TIER_ORDER]
    if bad:
        raise ValueError(f"Unknown tier(s): {bad}. Choose from {TIER_ORDER}")

    print("1) Loading ...")
    probe_backend()
    raw = load_raw(args.path)
    print(f"   rows: {len(raw):,}  distinct youths: {raw[KEY].nunique():,}  columns: {raw.shape[1]}")
    youth = add_features(one_row_per_youth(raw))
    youth = youth[youth["youth_social_media_hours"].between(0, 24)].copy()
    print(f"   youths after cleaning: {len(youth):,}")

    metas, shuf_checks = {}, {}
    for study in studies:
        sdir = os.path.join(args.out, study)
        os.makedirs(sdir, exist_ok=True)
        labeled, order = prepare_study(youth, study)
        counts = labeled["target"].value_counts().reindex(order)
        print(f"\n=== STUDY: {STUDIES[study]['title']}\n   youths: {len(labeled):,}  classes: "
              + ", ".join(f"{k}={v}" for k, v in counts.items()))
        tiers = tier_features(labeled)
        tr_idx, te_idx = train_test_split(labeled.index, test_size=0.2, stratify=labeled["target"], random_state=SEED)
        train, test = labeled.loc[tr_idx], labeled.loc[te_idx]
        assert set(train[KEY]).isdisjoint(set(test[KEY])), "LEAKAGE: same youth in train and test"
        assert train[KEY].is_unique and test[KEY].is_unique
        print(f"   train: {len(train):,}  test: {len(test):,}  (no youth appears in both)")

        metas[study] = {"train": int(len(train)), "test": int(len(test)), "class_counts": {k: int(v) for k, v in counts.items()}, "order": order}
        with open(os.path.join(sdir, "study_meta.json"), "w") as f:
            json.dump(metas[study], f, indent=2)

        if not args.aggregate_only:
            y_bin = (train["target"] == order[1]).astype(int).values
            audit = leakage_audit(train, y_bin, tiers, sdir)
            print("   leakage audit (TRAIN only), top columns:")
            print(audit.head(5)[["column", "first_tier", "norm_mutual_info", "used_in_main_model"]].round(3).to_string(index=False))
            for t in tiers_order:
                num, cat = tiers[t]
                print(f" tier {t}: {len(num)} numeric + {len(cat)} categorical raw columns", flush=True)
                run_tier(t, num, cat, train, test, order, sdir, args.quick, n_iter, folds)
            if HEADLINE_TIER in tiers_order:
                print("   sanity check: training on SHUFFLED labels (must collapse to chance) ...")
                sanity_check_shuffled(*tiers[HEADLINE_TIER], train, test, order, sdir)

    if args.no_aggregate:
        print("\nTier results cached. Run again with --aggregate-only to build summary.")
        return

    print("\n4) Aggregating ...")
    study_results = {}
    for study in studies:
        sdir = os.path.join(args.out, study)
        metas[study] = json.load(open(os.path.join(sdir, "study_meta.json")))
        study_results[study] = aggregate_study(sdir, metas[study]["order"])
        shuf_path = os.path.join(sdir, "sanity_check_shuffled_labels.json")
        if os.path.exists(shuf_path):
            shuf_checks[study] = json.load(open(shuf_path))

    kinfo, prof = None, None
    if not args.skip_kmeans:
        print("5) K-Means profiles ...")
        kinfo, prof = run_kmeans(youth, args.out)
        print(f"   K={kinfo['k']} silhouette={kinfo['silhouette']:.3f} stability(ARI)={kinfo['stability_ari']:.2f} "
              f"| chi-square p={kinfo['chi2_p']:.3g}, Cramer's V={kinfo['cramers_v']:.2f}")
        print(prof.to_string())

    build_summary(args.out, study_results, metas, kinfo, prof, shuf_checks)
    for study, res in study_results.items():
        res = res.copy()
        res["tier"] = pd.Categorical(res["tier"], TIER_ORDER, ordered=True)
        res["model"] = pd.Categorical(res["model"], model_order(), ordered=True)
        res = res.sort_values(["tier", "model"])
        print(f"\n=== TEST-SET RESULTS: {STUDIES[study]['title']}")
        print(res[["tier", "model", "accuracy", "balanced_accuracy", "macro_f1", "roc_auc", "best_by_cv"]].round(3).to_string(index=False))

    with open(os.path.join(args.out, "report.json"), "w", encoding="utf-8") as f:
        json.dump({
            "gradient_boosting_backend": GB_NAME,
            "studies": metas,
            "kmeans": kinfo,
            "shuffled_label_checks": shuf_checks,
            "notes": [
                "Models: K-Means, Ordinal Logistic Regression, Random Forest, XGBoost (+ Dummy baseline).",
                "Association only, not causation.",
                "Tier D contains opinion items that measure a similar attitude to Q7: sensitivity only.",
            ],
        }, f, indent=2, default=str)
    print(f"\nAll outputs saved in: {os.path.abspath(args.out)} (start with RESULTS_SUMMARY.md)")


if __name__ == "__main__":
    main()
