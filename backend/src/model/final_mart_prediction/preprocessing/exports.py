"""Private, ignored prepared datasets with explicit split/CV columns."""
import json
from pathlib import Path
from config import KEY


def export_frames(frames, assignments, output):
    from .splitting import apply_assignments
    directory = Path(output) / "prepared_datasets"
    directory.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for name, frame in frames.items():
        data = apply_assignments(frame, assignments)
        data.to_csv(directory / f"{name}.csv", index=False)
        manifest[name] = {"rows": len(data), "youth": data[KEY].nunique(),
                          "columns": list(data.columns),
                          "read_csv_string_columns": [KEY, "_linkage_pattern"],
                          "grain": "youth" if data[KEY].is_unique else "youth x scenario"}
    (directory / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
