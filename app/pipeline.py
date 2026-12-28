"""Run with python -m app.pipeline --data-dir PATH --output-dir PATH."""
import argparse
import csv
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import time

import duckdb

from app.dates import calendar_date
from app.normalization import lab_value, medication_name

FILES = {
    "patients": {"id": ["id"], "birth": ["birthdate"]},
    "conditions": {"patient": ["patient"], "code": ["code"], "description": ["description"],
                   "start": ["start"], "stop": ["stop"]},
    "medications": {"patient": ["patient"], "code": ["code"], "description": ["description"],
                    "start": ["start"], "stop": ["stop"]},
    "observations": {"patient": ["patient"], "code": ["code"], "date": ["date"],
                     "value": ["value"], "units": ["units"]},
}
COLS = {
    "conditions": ["person", "code", "description", "start_date", "stop_date"],
    "medications": ["person", "code", "drug", "start_date", "stop_date"],
    "observations": ["person", "code", "day", "value", "unit"],
}
TYPES = {
    "conditions": "person BIGINT, code VARCHAR, description VARCHAR, start_date DATE, stop_date DATE",
    "medications": "person BIGINT, code VARCHAR, drug VARCHAR, start_date DATE, stop_date DATE",
    "observations": "person BIGINT, code VARCHAR, day DATE, value DOUBLE, unit VARCHAR",
}
RULES = {
    "timestamp_to_calendar_date": "Keep the written date without timezone conversion for day-level comparisons.",
    "medication_name": "Standardize whitespace and case, and map recognized metformin products to their ingredient.",
    "hba1c_unit": "Convert IFCC mmol/mol to percent using 0.09148 × value + 2.152, or standardize percent labels.",
}


def rows(path: Path, kind: str):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, strict=True)
        if not reader.fieldnames:
            raise ValueError(f"{kind}: missing header")
        names = {name.strip().lower(): name for name in reader.fieldnames}
        if len(names) != len(reader.fieldnames):
            raise ValueError(f"{kind}: duplicate column names")
        mapping = {}
        for key, options in FILES[kind].items():
            found = next((names[name] for name in options if name in names), None)
            # STOP is optional in some exports.
            if found is None and key != "stop":
                raise ValueError(f"{kind}: missing column {options[0]}")
            mapping[key] = found
        number = 2
        while True:
            try:
                row = next(reader)
            except StopIteration:
                break
            except csv.Error:
                # A broken quoted field can consume subsequent lines. There
                # is no reliable record boundary at which to resume.
                raise ValueError(f"{kind}: malformed CSV near logical row {number}") from None
            if None in row:
                yield number, None
            else:
                yield number, {key: (row.get(name) or "").strip() if name else ""
                               for key, name in mapping.items()}
            number += 1


def required(value):
    if not value:
        raise ValueError("missing_value")
    return value


def run(data_dir: Path, output_dir: Path) -> dict:
    started = time.perf_counter()
    for name in FILES:
        if not (data_dir / f"{name}.csv").is_file():
            raise ValueError(f"Missing required file: {name}.csv")
    output_dir.mkdir(parents=True, exist_ok=True)
    stats = {name: Counter(read=0, valid=0, rejected=0, missing_rows=0) for name in FILES}
    normalized = Counter()
    # All source identifiers remain in the in-memory join map. Only integer
    # surrogate keys enter the analytical tables.
    with tempfile.TemporaryDirectory(dir=output_dir) as tmp:
        temp = Path(tmp)
        con = duckdb.connect(str(temp / "clinical.duckdb"))
        try:
            with (temp / "rejections.csv").open("w", newline="", encoding="utf-8") as log:
                writer = csv.writer(log)
                writer.writerow(["source", "row", "reason"])

                def reject(kind, number, reason):
                    stats[kind]["rejected"] += 1
                    stats[kind][reason] += 1
                    writer.writerow([kind + ".csv", number, reason])

                def note_fields(kind, row):
                    if row is not None:
                        required_keys = [key for key in FILES[kind]
                                         if key != "stop" and not (kind == "conditions" and key == "start")]
                        if kind == "medications":
                            required_keys = ["patient", "start"]
                        if any(not row[key] for key in required_keys) or (
                            kind == "medications" and not (row["code"] or row["description"])
                        ):
                            stats[kind]["missing_rows"] += 1
                        for key in ("birth", "start", "stop", "date"):
                            if len(row.get(key, "")) > 10:
                                normalized["timestamp_to_calendar_date"] += 1

                people = {}
                for number, row in rows(data_dir / "patients.csv", "patients"):
                    stats["patients"]["read"] += 1
                    note_fields("patients", row)
                    try:
                        if row is None:
                            raise ValueError("malformed_row")
                        ident = required(row["id"])
                        birth = calendar_date(required(row["birth"]))
                        if ident in people:
                            raise ValueError("duplicate")
                        people[ident] = birth
                    except ValueError as exc:
                        reject("patients", number, str(exc))
                keys = {ident: i for i, ident in enumerate(sorted(people), 1)}
                con.execute("CREATE TABLE patients(person BIGINT, birth DATE)")
                if keys:
                    con.executemany("INSERT INTO patients VALUES (?, ?)",
                                    [(keys[k], v) for k, v in people.items()])
                stats["patients"]["valid"] = len(keys)
                for kind in ("conditions", "medications", "observations"):
                    candidate = temp / (kind + ".csv")
                    with candidate.open("w", newline="", encoding="utf-8") as stream:
                        out = csv.writer(stream)
                        out.writerow(["row"] + COLS[kind])
                        for number, row in rows(data_dir / (kind + ".csv"), kind):
                            stats[kind]["read"] += 1
                            note_fields(kind, row)
                            try:
                                if row is None:
                                    raise ValueError("malformed_row")
                                ident = required(row["patient"])
                                if ident not in keys:
                                    raise ValueError("unknown_patient")
                                person = keys[ident]
                                code = row["code"] if kind == "medications" else required(row["code"])
                                if kind in ("conditions", "medications"):
                                    start = calendar_date(row["start"] if kind == "conditions" else required(row["start"]),
                                                          optional=kind == "conditions")
                                    stop = calendar_date(row["stop"], optional=True)
                                    if stop and start and stop < start:
                                        raise ValueError("date_order")
                                    if kind == "conditions":
                                        result = [person, code, required(row["description"]).lower(), start, stop]
                                    else:
                                        drug = medication_name(row["description"], code)
                                        if drug != " ".join(row["description"].lower().split()):
                                            normalized["medication_name"] += 1
                                        result = [person, code, drug, start, stop]
                                else:
                                    day = calendar_date(required(row["date"]))
                                    value, unit, changed = lab_value(code, required(row["value"]), required(row["units"]))
                                    if changed:
                                        normalized["hba1c_unit"] += 1
                                    result = [person, code, day, value, unit]
                                out.writerow([number, *result])
                            except ValueError as exc:
                                reject(kind, number, str(exc))
                    # DuckDB performs the large record-level deduplication.
                    columns = ", ".join(COLS[kind])
                    con.execute(f"CREATE TEMP TABLE stage (row_number BIGINT, {TYPES[kind]})")
                    con.execute("INSERT INTO stage SELECT * FROM read_csv(?, header=true, all_varchar=true)",
                                [str(candidate)])
                    con.execute(f"""CREATE TEMP TABLE ranked AS
                        SELECT *, row_number() OVER (PARTITION BY {columns} ORDER BY row_number) AS rn
                        FROM stage""")
                    duplicates = con.execute("SELECT row_number FROM ranked WHERE rn > 1 ORDER BY row_number")
                    while batch := duplicates.fetchmany(10000):
                        for (number,) in batch:
                            reject(kind, number, "duplicate")
                    con.execute(f"CREATE TABLE {kind} AS SELECT {columns} FROM ranked WHERE rn = 1")
                    stats[kind]["valid"] = con.execute(f"SELECT count(*) FROM {kind}").fetchone()[0]
                    con.execute("DROP TABLE ranked")
                    con.execute("DROP TABLE stage")
            report = {"mode": "synthetic demo" if data_dir.resolve() == (Path(__file__).resolve().parent.parent / "demo_data").resolve() else "local dataset",
                      "files": {k: dict(v) for k, v in stats.items()},
                      "normalization": {key: normalized.get(key, 0) for key in RULES},
                      "normalization_rules": RULES,
                      "seconds": round(time.perf_counter() - started, 3)}
            con.execute("CREATE TABLE metadata(report VARCHAR)")
            con.execute("INSERT INTO metadata VALUES (?)", [json.dumps(report)])
        finally:
            con.close()
        (temp / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        for name in ("clinical.duckdb", "rejections.csv", "report.json"):
            (temp / name).replace(output_dir / name)
    with (output_dir / "history.jsonl").open("a", encoding="utf-8") as history:
        history.write(json.dumps({"completed_utc": datetime.now(timezone.utc).isoformat(),
                                  "mode": report["mode"], "seconds": report["seconds"]}) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("runtime"))
    args = parser.parse_args()
    report = run(args.data_dir, args.output_dir)
    from app.research import research
    print(json.dumps({"ingestion": report, "research": research(args.output_dir / "clinical.duckdb")}, indent=2))


if __name__ == "__main__":
    main()
