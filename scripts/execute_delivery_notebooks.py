"""Execute delivery notebooks in-process and save real outputs, without a kernel socket."""
import argparse
import os
import tempfile
import json
from pathlib import Path

os.environ.setdefault("IPYTHONDIR", str(Path(tempfile.gettempdir()) / "brainrot-ipython"))
from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output
from traitlets.config import Config

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = (
    ROOT / "backend/src/eda/final_mart_backup_eda.ipynb",
    ROOT / "backend/src/model/final_mart_prediction/testing_evaluation/model_evaluation.ipynb",
)


def execute(path):
    notebook = json.loads(path.read_text(encoding="utf-8"))
    if notebook["nbformat"] != 4:
        raise ValueError("Expected a version-4 notebook")
    config = Config(); config.HistoryManager.hist_file = ":memory:"
    shell = InteractiveShell.instance(config=config)
    shell.reset(new_session=False)
    count = 0
    for cell in notebook["cells"]:
        if cell["cell_type"] != "code":
            continue
        number = shell.execution_count
        with capture_output(stdout=True, stderr=True, display=True) as captured:
            result = shell.run_cell("".join(cell["source"]), store_history=True)
        outputs = []
        if captured.stdout:
            outputs.append({"output_type": "stream", "name": "stdout", "text": captured.stdout})
        if captured.stderr:
            outputs.append({"output_type": "stream", "name": "stderr", "text": captured.stderr})
        for item in captured.outputs:
            outputs.append({"output_type": "display_data", "data": item.data, "metadata": item.metadata})
        cell["execution_count"], cell["outputs"] = number, outputs
        error = result.error_before_exec or result.error_in_exec
        if error:
            raise RuntimeError(f"Notebook failed: {path.name}, cell {number}: {error}")
        count += 1
    notebook["metadata"]["execution"] = {"engine": "IPython in-process", "code_cells_executed": count,
                                      "model_training_performed": False}
    if not all(isinstance(c["execution_count"], int) and c["execution_count"] > 0 for c in notebook["cells"] if c["cell_type"] == "code"):
        raise ValueError("Missing actual execution count")
    path.write_text(json.dumps(notebook, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Executed {path.relative_to(ROOT)}: {count} cells, outputs saved", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--notebook", type=Path, action="append")
    args = parser.parse_args()
    os.chdir(ROOT)
    for notebook in args.notebook or NOTEBOOKS:
        execute(notebook.resolve())
