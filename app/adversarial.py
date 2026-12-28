"""Isolated examples of malformed clinical data, for teaching and regression."""
import csv
from pathlib import Path
import shutil
import tempfile
from app.pipeline import run
from app.research import counts
from app.runtime import ROOT


def demonstrate():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        data = root / "input"
        shutil.copytree(ROOT / "demo_data", data)
        baseline = root / "baseline"
        run(data, baseline)
        expected = counts(baseline / "clinical.duckdb")["qualifying"]
        with (data / "observations.csv").open("a", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["fiction-000", "4548-4", "2021-01-01", "99", "unsupported"])
            writer.writerow(["fiction-000", "4548-4", "2021-02-30", "9", "%"])
            writer.writerow(["unknown-fixture", "4548-4", "2021-01-01", "9", "%"])
        output = root / "result"
        report = run(data, output)
        actual = counts(output / "clinical.duckdb")["qualifying"]
        reasons = report["files"]["observations"]
        unchanged = actual == expected
        return [{"case": label, "reason": reason, "passed": reasons.get(reason, 0) == 1 and unchanged}
                for label, reason in [("Unsupported lab unit", "unsupported_unit"),
                                      ("Impossible date", "invalid_date"),
                                      ("Unknown patient", "unknown_patient")]]
