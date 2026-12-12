"""Keep V1 transformations: median + one-hot; ordinal scaling and hours spline."""
from .transformers import make_preprocessor, numeric_distribution
from .feature_contract import NEW_FIELDS, SECOND_FIELDS


def prepare_features(train, features, algorithm):
    nominal = [c for c in (*NEW_FIELDS, *SECOND_FIELDS) if c in features]
    numeric = [c for c in features if c not in {"country", "gender_group", *nominal}]
    observed = [c for c in numeric if train[c].notna().any()]
    audit = numeric_distribution(train, observed)
    for col in numeric:
        if col not in audit:
            # SimpleImputer(median, keep_empty_features=True) retains an all-null
            # training column as zero. Never inspect validation/test to fill it.
            audit[col] = {"observed": 0, "missing": len(train), "empty_training_fallback": 0}
        audit[col]["imputation"] = "median"
    audit = {c: audit[c] for c in numeric}
    ordinal = algorithm == "ordinal_logistic"
    return make_preprocessor(audit, scale=ordinal, nominal_questions=nominal,
                             spline_columns=("youth_social_media_hours",) if ordinal else ())
