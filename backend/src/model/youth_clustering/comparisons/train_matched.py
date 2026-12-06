"""Run linked-youth clustering; implementation is grouped under matched/."""

import argparse
import json
from pathlib import Path

from matched.config import DEFAULT_CSV, FEATURES, OUTPUT, SEED
from matched.data import one_row_per_youth, source_rows
from matched.reporting import q7_code, score
from matched.training import run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--unique-youth", action="store_true", help="Average matched scenarios to one row per youth")
    parser.add_argument("--k-min", type=int, default=2)
    parser.add_argument("--k-max", type=int, default=10)
    args = parser.parse_args()
    result = run(args.path, args.output, range(args.k_min, args.k_max + 1), unique_youth=args.unique_youth)
    print(json.dumps({
        "source_rows": result["source_rows"], "distinct_youth": result["distinct_youth"],
        "train_rows": result["train_rows"], "test_rows": result["test_rows"],
        "selected_variant": result["selected_variant"], "selected_k": result["selected_k"],
        "train_silhouette": result["train_metrics"]["silhouette"],
        "test_silhouette": result["test_metrics"]["silhouette"],
    }, indent=2))


if __name__ == "__main__":
    main()
