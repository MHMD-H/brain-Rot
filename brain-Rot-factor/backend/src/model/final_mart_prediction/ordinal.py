"""Regularized ordinal, decomposition, and ensemble classifiers."""

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from sklearn.base import BaseEstimator, ClassifierMixin, clone
from sklearn.ensemble import HistGradientBoostingClassifier


class OrdinalLogistic(BaseEstimator, ClassifierMixin):
    """Regularized proportional-odds logistic regression for five ordered classes (1..5)."""

    def __init__(self, C=1.0, max_iter=300):
        self.C = C
        self.max_iter = max_iter

    def fit(self, X, y):
        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=int)
        self.classes_ = np.arange(1, 6)
        if X.ndim != 2 or not np.isfinite(X).all() or not np.isin(y, self.classes_).all():
            raise ValueError("Expected finite 2D features and Q7 codes 1–5")
        if len(np.unique(y)) != 5:
            raise ValueError("Each training fold needs all five Q7 classes")
        n = X.shape[1]
        empirical = np.array([(y <= k).mean() for k in range(1, 5)])
        thresholds = np.log(np.clip(empirical, 1e-5, 1 - 1e-5) / np.clip(1 - empirical, 1e-5, 1))
        start = np.r_[np.zeros(n), thresholds[0], np.log(np.maximum(np.diff(thresholds), 1e-3))]

        def loss(params):
            beta = params[:n]
            cut = np.r_[params[n], params[n] + np.cumsum(np.exp(np.clip(params[n + 1:], -15, 15)))]
            cumulative = expit(cut[None, :] - X @ beta[:, None])
            probs = np.diff(np.c_[np.zeros(len(X)), cumulative, np.ones(len(X))], axis=1)
            chosen = np.clip(probs[np.arange(len(y)), y - 1], 1e-12, 1)
            return -np.log(chosen).mean() + np.dot(beta, beta) / (2 * self.C * len(y))

        result = minimize(loss, start, method="L-BFGS-B", options={"maxiter": self.max_iter})
        if not result.success and not np.isfinite(result.fun):
            raise RuntimeError(f"Ordinal optimization failed: {result.message}")
        self.coef_ = result.x[:n]
        self.thresholds_ = np.r_[result.x[n], result.x[n] + np.cumsum(np.exp(result.x[n + 1:]))]
        self.converged_ = bool(result.success)
        return self

    def predict_proba(self, X):
        X = np.asarray(X, dtype=float)
        cumulative = expit(self.thresholds_[None, :] - X @ self.coef_[:, None])
        return np.diff(np.c_[np.zeros(len(X)), cumulative, np.ones(len(X))], axis=1)

    def predict(self, X):
        return self.classes_[self.predict_proba(X).argmax(axis=1)]


class OrdinalDecompositionClassifier(BaseEstimator, ClassifierMixin):
    """Frank & Hall ordinal binary decomposition P(y > k) with monotonicity clamp."""

    def __init__(self, max_depth=6, learning_rate=0.04, max_iter=350, min_samples_leaf=30,
                 l2_regularization=3.0, random_state=42):
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.max_iter = max_iter
        self.min_samples_leaf = min_samples_leaf
        self.l2_regularization = l2_regularization
        self.random_state = random_state

    def fit(self, X, y):
        y = np.asarray(y, dtype=int)
        self.classes_ = np.sort(np.unique(y))
        if len(self.classes_) < 2:
            raise ValueError("Need at least two ordered classes")
        self.estimators_ = []
        for threshold in self.classes_[:-1]:
            clf = HistGradientBoostingClassifier(
                max_depth=self.max_depth,
                learning_rate=self.learning_rate,
                max_iter=self.max_iter,
                min_samples_leaf=self.min_samples_leaf,
                l2_regularization=self.l2_regularization,
                random_state=self.random_state,
            )
            clf.fit(X, (y > threshold).astype(int))
            self.estimators_.append(clf)
        return self

    def predict_proba(self, X):
        p_gt = np.column_stack([est.predict_proba(X)[:, 1] for est in self.estimators_])
        for j in range(1, p_gt.shape[1]):
            p_gt[:, j] = np.minimum(p_gt[:, j - 1], p_gt[:, j])
        probs = np.zeros((len(X), len(self.classes_)), dtype=float)
        probs[:, 0] = 1.0 - p_gt[:, 0]
        for j in range(1, len(self.classes_) - 1):
            probs[:, j] = p_gt[:, j - 1] - p_gt[:, j]
        probs[:, -1] = p_gt[:, -1]
        probs = np.clip(probs, 1e-9, 1.0)
        return probs / probs.sum(axis=1, keepdims=True)

    def predict(self, X):
        return self.classes_[np.argmax(self.predict_proba(X), axis=1)]


class SoftVotingEnsemble(BaseEstimator, ClassifierMixin):
    """Weighted probability average across heterogeneous scikit-learn classifiers."""

    def __init__(self, estimators, weights=None, prefitted=False):
        self.estimators = estimators
        self.weights = weights
        self.prefitted = prefitted

    def fit(self, X, y):
        y = np.asarray(y, dtype=int)
        self.classes_ = np.sort(np.unique(y))
        if self.prefitted:
            self.fitted_ = list(self.estimators)
        else:
            self.fitted_ = [(name, clone(est).fit(X, y)) for name, est in self.estimators]
        if self.weights is None:
            self.weights_ = np.ones(len(self.fitted_), dtype=float) / len(self.fitted_)
        else:
            w = np.asarray(self.weights, dtype=float)
            self.weights_ = w / w.sum()
        return self

    def predict_proba(self, X):
        estimators = list(self.estimators) if (self.prefitted and not hasattr(self, "fitted_")) else self.fitted_
        if not hasattr(self, "weights_"):
            w = np.ones(len(estimators), dtype=float) if self.weights is None else np.asarray(self.weights, dtype=float)
            weights = w / w.sum()
        else:
            weights = self.weights_
        blended = None
        for (_, est), weight in zip(estimators, weights):
            probs = est.predict_proba(X)
            blended = probs * weight if blended is None else blended + probs * weight
        return blended

    def predict(self, X):
        estimators = list(self.estimators) if (self.prefitted and not hasattr(self, "fitted_")) else self.fitted_
        classes = getattr(self, "classes_", getattr(estimators[0][1], "classes_", None))
        return classes[np.argmax(self.predict_proba(X), axis=1)]


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    from training import run

    parser = argparse.ArgumentParser(description="Train and evaluate both ordinal-logistic feature sets")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).resolve().parent / "output" / "ordinal_only")
    args = parser.parse_args()
    report = run(args.input, args.output, algorithms=("ordinal_logistic",))
    print(f"Ordinal comparisons complete. Report: {args.output / 'report.md'}")
