"""Read-only checks for dataset-local SQL documentation and mart projection.

No imports from preprocessing/model code, no SQL execution, no CSV generation.
"""
import csv
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DOCS = {
    "bronze": ["flash_eurobarometer_579/docs/youth", "flash_eurobarometer_579/docs/parents", "brain-Rot-Phase1-UKHLS/docs", "nature_cognitive/docs/mendeley", "nature_cognitive/docs/interruption"],
    "silver": ["flash_eurobarometer_579/docs/youth", "flash_eurobarometer_579/docs/parents", "brain-Rot-Phase2-Silver-UKHLS/docs", "nuture_data/docs/mendeley", "nuture_data/docs/interruption"],
    "gold": ["flash_eurobarometer_579/docs/youth", "flash_eurobarometer_579/docs/parents", "brain-Rot-Phase3-Gold-UKHLS/docs", "nuture_data/docs/mendeley", "nuture_data/docs/interruption"],
}


def projection(sql):
    selected = sql[sql.index("SELECT ROW_NUMBER()"):sql.index("FROM gold.v_eb_youth_16_18 AS y")]
    selected = re.sub(r"--[^\n]*", "", selected).removeprefix("SELECT ")
    parts, level, start = [], 0, 0
    for i, char in enumerate(selected):
        if char == "(": level += 1
        elif char == ")": level -= 1
        elif char == "," and level == 0:
            parts.append(selected[start:i].strip()); start = i + 1
    parts.append(selected[start:].strip())
    return [re.search(r"(?:AS\s+|\.)(\w+)\s*$", part, re.I).group(1) for part in parts]


def check():
    failures = []
    pages = list((ROOT / "sql").rglob("*.md")) + [ROOT / "docs/WAREHOUSE_INDEX.md"]
    for page in pages:
        text = page.read_text(encoding="utf-8-sig")
        for target in re.findall(r"\]\(([^)]+)\)", text):
            path = unquote(target.split("#")[0])
            if path and not re.match(r"^[a-z]+:", path, re.I) and not (page.parent / path).resolve().exists():
                failures.append(f"Broken link in {page.relative_to(ROOT)}: {target}")
    for layer, folders in SOURCE_DOCS.items():
        for folder in folders:
            path = ROOT / "sql" / layer / folder / "README.md"
            if not path.exists() or len(re.findall(r"^## [1-8]\. ", path.read_text(encoding="utf-8"), re.M)) != 8:
                failures.append(f"Missing/inconsistent source document: {layer}/{folder}")
            if layer == "gold" and not path.with_name("LINEAGE.md").is_file():
                failures.append(f"Missing source lineage: {folder}")
    final = ROOT / "sql/gold/docs/final_mart"
    with (final / "feature_catalog.csv").open(encoding="utf-8", newline="") as handle:
        names = [r["column"] for r in csv.DictReader(handle)]
    with (final / "feature_lineage.csv").open(encoding="utf-8", newline="") as handle:
        lineage = [r["column"] for r in csv.DictReader(handle)]
    current = (ROOT / "sql/gold/008_five_source_final_mart.sql").read_text(encoding="utf-8-sig")
    original = subprocess.check_output(["git", "show", "HEAD:sql/gold/008_five_source_final_mart.sql"], cwd=ROOT).decode("utf-8-sig")
    if len(names) != 62 or len(set(names)) != 62 or names != lineage or names != projection(current):
        failures.append("62-field SQL/catalog/lineage disagreement")
    # HEAD may already contain the committed 62-column expansion. Compare the
    # preserved prefix, rather than requiring HEAD itself to be a 55-column view.
    if len(projection(original)) < 55 or names[:55] != projection(original)[:55]:
        failures.append("Original 55-field SQL projection changed")
    for rel in ("sql/silver/flash_eurobarometer_579/004_age_cohort_views.sql", "sql/gold/flash_eurobarometer_579/004_age_reporting_views.sql", "sql/gold/008_five_source_final_mart.sql", "sql/gold/009_validate_final_mart_features.sql"):
        if "youth_first_smartphone" in (ROOT / rel).read_text(encoding="utf-8-sig"):
            failures.append("Derived Smartphone feature still present: " + rel)
    if (ROOT / "docs/warehouse").exists():
        failures.append("Superseded centralized documentation still exists")
    if failures:
        raise AssertionError("\n".join(failures))
    return {"dataset_layer_documents": 15, "lineage_documents": 5, "markdown_pages": len(pages), "final_columns": 62,
            "original_55_columns": "unchanged", "derived_smartphone_columns": "absent", "local_links": "PASS"}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
