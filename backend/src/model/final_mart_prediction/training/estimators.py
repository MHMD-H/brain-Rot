"""Estimator definitions and frozen search grids used by the current V2 workflow."""
from catboost import CatBoostClassifier
from xgboost import XGBClassifier
from config import SEED
from ordinal import OrdinalLogistic

def make_estimator(algorithm, parameters, use_gpu=True):
    if algorithm == "ordinal_logistic":
        return OrdinalLogistic(n_classes=2, max_iter=500, **parameters)
    if algorithm == "catboost":
        return CatBoostClassifier(
            loss_function="Logloss", eval_metric="Accuracy", verbose=False,
            random_seed=SEED, thread_count=4, allow_writing_files=False,
            task_type="GPU" if use_gpu else "CPU", devices="0",
            **parameters,
        )
    if algorithm == "xgboost":
        return XGBClassifier(
            objective="binary:logistic", eval_metric="logloss", random_state=SEED,
            n_jobs=4, tree_method="hist", device="cuda" if use_gpu else "cpu",
            **parameters,
        )
    raise ValueError(f"Unsupported algorithm: {algorithm}")


GRIDS = {
    "ordinal_logistic": [{"C": value} for value in (0.1, 1.0, 10.0)],
    "catboost": [
        {"iterations": 400, "depth": 4, "learning_rate": 0.04, "l2_leaf_reg": 3},
        {"iterations": 600, "depth": 5, "learning_rate": 0.04, "l2_leaf_reg": 5},
        {"iterations": 400, "depth": 6, "learning_rate": 0.06, "l2_leaf_reg": 7},
        {"iterations": 700, "depth": 6, "learning_rate": 0.03, "l2_leaf_reg": 5},
    ],
    "xgboost": [
        {"n_estimators": 300, "max_depth": 2, "learning_rate": 0.04,
         "subsample": 0.9, "colsample_bytree": 0.9, "min_child_weight": 3},
        {"n_estimators": 450, "max_depth": 3, "learning_rate": 0.04,
         "subsample": 0.9, "colsample_bytree": 0.9, "min_child_weight": 3},
        {"n_estimators": 300, "max_depth": 4, "learning_rate": 0.06,
         "subsample": 0.85, "colsample_bytree": 0.9, "min_child_weight": 5},
        {"n_estimators": 500, "max_depth": 3, "learning_rate": 0.025,
         "subsample": 0.85, "colsample_bytree": 0.8, "min_child_weight": 5},
    ],
}


def encoded_target(frame, algorithm):
    values = frame["_binary_target"].to_numpy(dtype=int)
    return values if algorithm == "ordinal_logistic" else values - 1

