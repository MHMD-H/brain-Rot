"""Load and validate the current 55-column final-mart export."""

from pathlib import Path
import sys

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from data import FinalMartData  # noqa: E402
from preprocessing.feature_contract import MART_COLUMNS, PRIORITY2_INTEGRATED  # noqa: E402

DEFAULT_INPUT = Path(r"C:\Users\moham_f78sqay\Desktop\converted\final-mart-V1.csv")


def load_final_mart(path=DEFAULT_INPUT):
    """Validate the V1 export and return its frame plus its source audit."""
    loader = FinalMartData(path, columns=MART_COLUMNS,
                           feature_columns=PRIORITY2_INTEGRATED)
    frame = loader.load()
    return loader, frame, loader.audit(frame)
