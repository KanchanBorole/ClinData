"""Select an explicit demo or locally prepared dataset."""
import json
import os
from pathlib import Path
from dotenv import load_dotenv
from app.pipeline import run

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
MODE = os.environ.get("CLINDATA_MODE", "demo").lower()
if MODE not in {"demo", "local"}:
    raise ValueError("CLINDATA_MODE must be demo or local")
OUTPUT = Path(os.environ.get("CLINDATA_OUTPUT", ROOT / "runtime" / ("demo" if MODE == "demo" else "full")))
DB = OUTPUT / "clinical.duckdb"


def ensure_demo():
    """Initialize demo data only in demo mode. Local mode never falls back."""
    if not DB.exists():
        if MODE == "local":
            raise FileNotFoundError("Local database is missing. Run the pipeline first.")
        run(ROOT / "demo_data", OUTPUT)
    mode = json.loads((OUTPUT / "report.json").read_text(encoding="utf-8"))["mode"]
    if MODE == "demo" and mode != "synthetic demo":
        raise ValueError("Demo mode requires the bundled synthetic demo database.")


def report():
    ensure_demo()
    return json.loads((OUTPUT / "report.json").read_text(encoding="utf-8"))
