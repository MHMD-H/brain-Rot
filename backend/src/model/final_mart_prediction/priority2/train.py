"""Compare feature group two with the first group on identical youths and split."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from priority1.config import NEW_FIELDS
from priority1.train import run
from priority2.config import COMPARISON_PAIRS, FEATURE_SETS, MART_COLUMNS, SECOND_FIELDS

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "output_priority2_three_class")
    parser.add_argument("--labels", choices=("five", "three"), default="three")
    parser.add_argument("--algorithm", choices=("all", "ordinal_logistic", "ogboost", "catboost"), default="all")
    args = parser.parse_args()
    algorithms = ("ordinal_logistic", "ogboost", "catboost") if args.algorithm == "all" else (args.algorithm,)
    result = run(args.input, args.output, algorithms=algorithms, labels=args.labels,
                 feature_sets=FEATURE_SETS, mart_columns=MART_COLUMNS,
                 nominal_fields=NEW_FIELDS + SECOND_FIELDS,
                 comparison_pairs=COMPARISON_PAIRS, experiment_name="priority 2")
    print(f"Saved {len(result['experiments'])} experiments to {args.output}")
