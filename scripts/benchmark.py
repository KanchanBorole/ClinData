"""Benchmark a generated, disposable clinical dataset without loading it into RAM."""
import argparse
import csv
from datetime import date, timedelta
import json
from pathlib import Path
import tempfile
import time

from app.pipeline import run
from app.research import counts, research


def generate(folder: Path, observations: int, patients: int):
    folder.mkdir()
    with (folder / "patients.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Id", "BIRTHDATE"])
        writer.writerows([f"sample-{i}", "1980-01-01"] for i in range(patients))
    with (folder / "conditions.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["PATIENT", "CODE", "DESCRIPTION", "START", "STOP"])
        writer.writerows([f"sample-{i}", "44054006", "Diabetes", "2022-01-01", ""]
                         for i in range(patients))
    with (folder / "medications.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["PATIENT", "CODE", "DESCRIPTION", "START", "STOP"])
        for i in range(patients):
            writer.writerow([f"sample-{i}", "6809", "Metformin", "2020-01-01", ""])
    first = date(2020, 1, 1)
    with (folder / "observations.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["PATIENT", "CODE", "DATE", "VALUE", "UNITS"])
        for i in range(observations):
            day = first + timedelta(days=i // patients)
            writer.writerow([f"sample-{i % patients}", "4548-4", day, "6.4", "%"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--observations", type=int, default=1480409)
    parser.add_argument("--patients", type=int, default=3539)
    parser.add_argument("--work-dir", type=Path, default=Path("work"))
    args = parser.parse_args()
    if args.observations < 0 or args.patients < 1:
        parser.error("observations must be nonnegative and patients positive")
    args.work_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.work_dir) as tmp:
        root = Path(tmp)
        generate(root / "input", args.observations, args.patients)
        started = time.perf_counter()
        report = run(root / "input", root / "output")
        db = root / "output" / "clinical.duckdb"
        expected = min(args.patients, max(0, args.observations - args.patients))
        assert report["files"]["observations"]["valid"] == args.observations
        assert counts(db)["qualifying"] == expected
        result = research(db)
        print(json.dumps({"pipeline_seconds": round(time.perf_counter() - started, 3),
                          "files": report["files"], "research": result}, indent=2))


if __name__ == "__main__":
    main()
