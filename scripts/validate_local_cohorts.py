"""Check source-level cohort selection without exporting individual responses.

Usage: python scripts/validate_local_cohorts.py --ukhls-zip PATH --mendeley-csv PATH
The UKHLS path accepts either the source ZIP or its extracted CSV.
The two FL579 Silver CSVs are read from data/silver_exports by default.
"""

import argparse
import csv
import io
import json
import zipfile
from contextlib import nullcontext
from collections import Counter
from pathlib import Path


AGE_LABELS = {"16 years old": 16, "17 years old": 17, "18 years old": 18,
              "4": 16, "5": 17, "6": 18}


def eurobarometer(path, source_id):
    counts = Counter()
    ids = set()
    cohort_keys = set()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            counts["all"] += 1
            person_id = row["participant_id"].strip()
            if not person_id or person_id in ids:
                counts["invalid_keys"] += 1
            ids.add(person_id)
            age = AGE_LABELS.get(row["response_sd2"].strip())
            if age is None:
                counts["excluded_age"] += 1
            else:
                counts[f"age_{age}"] += 1
                cohort_keys.add((source_id, person_id, None))
    counts["cohort"] = sum(counts[f"age_{n}"] for n in (16, 17, 18))
    assert counts["all"] == counts["cohort"] + counts["excluded_age"]
    assert counts["invalid_keys"] == 0
    assert len(cohort_keys) == counts["cohort"]
    return dict(counts), cohort_keys


def ukhls(path):
    counts = Counter()
    ids = set()
    cohort_keys = set()
    archive_context = zipfile.ZipFile(path) if zipfile.is_zipfile(path) else nullcontext(None)
    with archive_context as archive:
        raw_context = archive.open(archive.namelist()[0]) if archive else path.open("rb")
        with io.TextIOWrapper(raw_context, encoding="utf-8-sig", newline="") as handle:
            rows = csv.reader(handle, delimiter=";")
            header1, header2 = next(rows), next(rows)
            # Header 1 has 2848 names. Header 2's 635 derived names begin
            # in column 1, so the derived age's data position is 3342.
            age_index = sum(bool(x) for x in header1) + header2.index("o_age_dv") - 1
            assert header1[0] == "pidp" and len(header1) == 3483 and age_index == 3342
            for row in rows:
                counts["all"] += 1
                if len(row) != len(header1):
                    counts["invalid_width"] += 1
                    continue
                person_id = row[0].strip()
                if not person_id or person_id in ids:
                    counts["invalid_keys"] += 1
                ids.add(person_id)
                age = row[age_index].strip()
                if age in {"16", "17", "18"}:
                    counts[f"age_{age}"] += 1
                    cohort_keys.add(("UKHLS_wave15", person_id, 15))
                else:
                    counts["excluded_age"] += 1
    counts["cohort"] = sum(counts[f"age_{n}"] for n in (16, 17, 18))
    assert counts["all"] == counts["cohort"] + counts["excluded_age"]
    assert counts["invalid_keys"] == counts["invalid_width"] == 0
    assert len(cohort_keys) == counts["cohort"]
    return dict(counts), cohort_keys


def mendeley(path):
    counts = Counter()
    ids = set()
    cohort_keys = set()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            counts["all"] += 1
            person_id = row["ID"].strip()
            if not person_id or person_id in ids:
                counts["invalid_keys"] += 1
            ids.add(person_id)
            age_18 = row["Age"].strip() == "18"
            counts["raw_age_18"] += age_18
            rejected = float(row["RSPAN"]) > 1 or float(row["N_TLX_Av"]) > 100
            if rejected:
                counts["domain_rejected"] += 1
            elif age_18:
                counts["cohort"] += 1
                cohort_keys.add(("Mendeley_survey", person_id, None))
            else:
                counts["valid_other_age"] += 1
    counts["valid_all"] = counts["all"] - counts["domain_rejected"]
    assert counts["valid_all"] == counts["cohort"] + counts["valid_other_age"]
    assert counts["invalid_keys"] == 0
    assert len(cohort_keys) == counts["cohort"]
    return dict(counts), cohort_keys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eb-silver-dir", type=Path, default=Path("data/silver_exports"))
    parser.add_argument("--ukhls-zip", required=True, type=Path)
    parser.add_argument("--mendeley-csv", required=True, type=Path)
    args = parser.parse_args()
    results = {}
    keys = set()
    for source, filename in (("FL579_youth_v1.0.0", "silver_eb_fl579_youths.csv"),
                             ("FL579_parent_v1.0.0", "silver_eb_fl579_parents.csv")):
        results[source], cohort_keys = eurobarometer(args.eb_silver_dir / filename, source)
        assert keys.isdisjoint(cohort_keys)
        keys.update(cohort_keys)
    for source, fn, path in (("UKHLS_wave15", ukhls, args.ukhls_zip),
                             ("Mendeley_survey", mendeley, args.mendeley_csv)):
        results[source], cohort_keys = fn(path)
        assert keys.isdisjoint(cohort_keys)
        keys.update(cohort_keys)
    results["integrated_age_rows"] = len(keys)
    with (args.eb_silver_dir / "silver_eb_fl579_question_metadata.csv").open(
        encoding="utf-8-sig", newline=""
    ) as handle:
        metadata = [row for row in csv.DictReader(handle)
                    if row["sample"] == "parents" and row["source_column"] == "sd2"]
    with Path("sql/bronze/flash_eurobarometer_579/columns.csv").open(
        encoding="utf-8-sig", newline=""
    ) as handle:
        source_columns = [row for row in csv.DictReader(handle)
                          if "parents" in row["file"] and row["column_name"] == "sd2"]
    assert len(metadata) == len(source_columns) == 1
    assert metadata[0]["target_column"] == "response_sd2"
    assert "How old is your child?" in metadata[0]["question_text"]
    assert json.loads(source_columns[0]["value_labels_from_stata"])["6"] == "18 years old"
    assert results["FL579_parent_v1.0.0"]["age_18"] == 288
    results["parent_sd2_lineage"] = "verified: source sd2 code 6 -> Silver response_sd2 -> age 18 display"
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
