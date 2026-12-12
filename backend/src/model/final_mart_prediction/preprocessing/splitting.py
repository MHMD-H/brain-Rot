"""Shared outer/CV assignments by original respondent ID, never by scenario ID."""
import pandas as pd
from sklearn.model_selection import StratifiedKFold, train_test_split
from config import KEY



def make_assignments(binary, seed=42):
    youth = binary[[KEY, "_binary_target", "_fully_matched"]].drop_duplicates(KEY).sort_values(KEY)
    parts = []
    # Split each linkage population independently. Matched membership therefore
    # reproduces the historical seed-42 V1 split; the all-youth run extends it.
    for _, group in youth.groupby("_fully_matched", sort=True):
        train, test = train_test_split(group, test_size=.2, random_state=seed,
                                       stratify=group["_binary_target"])
        train = train.sort_values(KEY).copy()
        train["split"], train["cv_fold"] = "train", -1
        folds = StratifiedKFold(n_splits=3, shuffle=True, random_state=seed)
        for fold, (_, validation) in enumerate(folds.split(train, train["_binary_target"])):
            train.iloc[validation, train.columns.get_loc("cv_fold")] = fold
        test = test.copy()
        test["split"], test["cv_fold"] = "test", -1
        parts.extend([train, test])
    result = pd.concat(parts, ignore_index=True).sort_values(KEY).reset_index(drop=True)
    if result[KEY].duplicated().any() or len(result) != binary[KEY].nunique():
        raise AssertionError("Invalid youth assignments")
    return result


def apply_assignments(frame, assignments):
    result = frame.merge(assignments[[KEY, "split", "cv_fold"]], on=KEY,
                         validate="many_to_one", how="left")
    if result["split"].isna().any():
        raise ValueError("Missing respondent assignment")
    return result
