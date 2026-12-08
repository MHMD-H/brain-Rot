"""Youth-level and repeated-row metrics for binary perceived-impact models."""

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score, recall_score

CLASSES = (1, 2)
CLASS_NAMES = {1: "positive", 2: "negative"}


def aggregate_predictions(rows, probabilities, key, target, target_map):
    """Average scenario probabilities per youth and verify stable Q7 labels."""
    if len(rows) != len(probabilities) or probabilities.ndim != 2 or probabilities.shape[1] != 2:
        raise ValueError("Expected one two-class probability vector per input row")
    frame = pd.DataFrame(probabilities, index=rows[key].astype(str))
    averaged = frame.groupby(level=0, sort=True).mean()
    truth_frame = rows.assign(**{key: rows[key].astype(str)}).groupby(key)[target]
    if truth_frame.nunique(dropna=False).gt(1).any():
        raise ValueError("A youth has conflicting Q7 responses")
    truth = truth_frame.first().reindex(averaged.index).map(target_map).to_numpy(dtype=int)
    predicted = averaged.to_numpy().argmax(axis=1) + 1
    return averaged.index.tolist(), truth, predicted


def score(y_true, y_pred):
    """Return accuracy, both class recalls, macro scores and confusion matrix."""
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, labels=CLASSES,
                                   average="macro", zero_division=0)),
        "macro_recall": float(recall_score(y_true, y_pred, labels=CLASSES,
                                            average="macro", zero_division=0)),
        "class_recall": {
            CLASS_NAMES[c]: float(recall_score(y_true, y_pred, labels=[c],
                                               average="macro", zero_division=0))
            for c in CLASSES
        },
        "support": {CLASS_NAMES[c]: int(np.sum(np.asarray(y_true) == c)) for c in CLASSES},
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=CLASSES).tolist(),
    }
