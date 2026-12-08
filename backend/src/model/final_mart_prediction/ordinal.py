"""Regularized proportional-odds logistic regression for three ordered classes."""

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from sklearn.base import BaseEstimator, ClassifierMixin


class OrdinalLogistic(BaseEstimator, ClassifierMixin):
    def __init__(self, C=1.0, max_iter=300, n_classes=3):
        self.C = C
        self.max_iter = max_iter
        self.n_classes = n_classes

    def fit(self, X, y):
        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=int)
        self.classes_ = np.arange(1, self.n_classes + 1)
        if X.ndim != 2 or not np.isfinite(X).all() or not np.isin(y, self.classes_).all():
            raise ValueError(f"Expected finite 2D features and Q7 codes 1-{self.n_classes}")
        if len(np.unique(y)) != self.n_classes:
            raise ValueError(f"Each training fold needs all {self.n_classes} Q7 classes")
        n = X.shape[1]
        empirical = np.array([(y <= k).mean() for k in range(1, self.n_classes)])
        thresholds = np.log(np.clip(empirical, 1e-5, 1-1e-5) / np.clip(1-empirical, 1e-5, 1))
        start = np.r_[np.zeros(n), thresholds[0], np.log(np.maximum(np.diff(thresholds), 1e-3))]

        def loss(params):
            beta = params[:n]
            cut = np.r_[params[n], params[n] + np.cumsum(np.exp(np.clip(params[n+1:], -15, 15)))]
            cumulative = expit(cut[None, :] - X @ beta[:, None])
            probs = np.diff(np.c_[np.zeros(len(X)), cumulative, np.ones(len(X))], axis=1)
            chosen = np.clip(probs[np.arange(len(y)), y-1], 1e-12, 1)
            return -np.log(chosen).mean() + np.dot(beta, beta) / (2 * self.C * len(y))

        result = minimize(loss, start, method="L-BFGS-B", options={"maxiter": self.max_iter})
        if not result.success and not np.isfinite(result.fun):
            raise RuntimeError(f"Ordinal optimization failed: {result.message}")
        self.coef_ = result.x[:n]
        self.thresholds_ = np.r_[result.x[n], result.x[n] + np.cumsum(np.exp(result.x[n+1:]))]
        self.converged_ = bool(result.success)
        return self

    def predict_proba(self, X):
        X = np.asarray(X, dtype=float)
        cumulative = expit(self.thresholds_[None, :] - X @ self.coef_[:, None])
        return np.diff(np.c_[np.zeros(len(X)), cumulative, np.ones(len(X))], axis=1)

    def predict(self, X):
        return self.classes_[self.predict_proba(X).argmax(axis=1)]


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    from training import run

    parser = argparse.ArgumentParser(description="Train and evaluate both ordinal-logistic feature sets")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).resolve().parent / "output_three_class" / "ordinal_only")
    args = parser.parse_args()
    report = run(args.input, args.output, algorithms=("ordinal_logistic",))
    print(f"Ordinal comparisons complete. Report: {args.output / 'report.md'}")
