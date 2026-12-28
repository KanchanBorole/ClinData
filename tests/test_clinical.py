from datetime import date
import csv
from pathlib import Path

import duckdb
import pytest
from fastapi.testclient import TestClient
from app.dates import age_on, calendar_date
from app.normalization import lab_value, medication_name
from app.pipeline import run
from app.research import counts, disclose
from app.date_shifting import demonstrate as shift
from app.adversarial import demonstrate
from scripts.generate_demo import generate


@pytest.fixture
def prepared(tmp_path):
    data = tmp_path / "data"
    generate(data)
    output = tmp_path / "output"
    report = run(data, output)
    return data, output, report


def append(path, row):
    with path.open("a", newline="", encoding="utf-8") as stream:
        csv.writer(stream).writerow(row)


def test_dates_and_age():
    assert calendar_date("2020-06-15T23:59:00-05:00") == date(2020, 6, 15)
    assert age_on(date(2002, 6, 16), date(2020, 6, 15)) == 17
    assert age_on(date(2002, 6, 15), date(2020, 6, 15)) == 18
    assert age_on(date(2000, 2, 29), date(2018, 2, 28)) == 17
    with pytest.raises(ValueError):
        calendar_date("2021-02-30")
    with pytest.raises(ValueError):
        calendar_date("2020-01-01T25:00:00")


def test_normalization():
    assert medication_name("Metformin hydrochloride 500 MG", "unknown") == "metformin"
    assert medication_name("unmapped label", "6809") == "metformin"
    value, unit, changed = lab_value("4548-4", "48", "mmol/mol")
    assert value == pytest.approx(6.54304)
    assert unit == "%" and changed
    for value, unit in [("NaN", "%"), ("5", "mg/dL"), ("", "%")]:
        with pytest.raises(ValueError):
            lab_value("4548-4", value, unit)


def test_research_and_dedup(prepared):
    data, output, report = prepared
    db = output / "clinical.duckdb"
    result = counts(db)
    assert result == {"diagnosis": 48, "medication": 60, "both": 48,
                      "age_eligible": 48, "qualifying": 35}
    append(data / "observations.csv", ["fiction-000", "4548-4", "2020-07-01", "6.4", "%"])
    append(data / "observations.csv", ["fiction-040", "4548-4", "2020-06-15", "9", "%"])
    append(data / "medications.csv", ["fiction-000", "6809", "Metformin", "2021-01-01", ""])
    report = run(data, output)
    assert report["files"]["observations"]["duplicate"] == 1
    assert counts(db)["qualifying"] == 35
    assert "fiction-" not in (output / "rejections.csv").read_text()


def test_invalid_records(prepared):
    data, output, _ = prepared
    for row in [["fiction-000", "4548-4", "2021-01-01", "99", "bad"],
                ["fiction-000", "4548-4", "2021-02-30", "99", "%"],
                ["missing", "4548-4", "2021-01-01", "99", "%"]]:
        append(data / "observations.csv", row)
    append(data / "patients.csv", ["missing-birth", ""])
    append(data / "medications.csv", ["fiction-001", "6809", "Metformin", "bad", ""])
    report = run(data, output)
    obs = report["files"]["observations"]
    assert all(obs[reason] == 1 for reason in ("unsupported_unit", "invalid_date", "unknown_patient"))
    assert report["files"]["patients"]["missing_value"] == 1
    assert report["files"]["medications"]["invalid_date"] == 1
    assert counts(output / "clinical.duckdb")["qualifying"] == 35
    assert "missing-birth" not in (output / "report.json").read_text()
    assert "fiction-" not in (output / "rejections.csv").read_text()


def test_missing_file(tmp_path):
    with pytest.raises(ValueError, match="Missing required file"):
        run(tmp_path, tmp_path / "out")


def test_threshold_and_suppression(prepared):
    _, output, _ = prepared
    db = output / "clinical.duckdb"
    assert counts(db, threshold=6.4)["qualifying"] == 0
    assert counts(db, threshold=5.7, lab_from=date(2021, 1, 1))["qualifying"] == 0
    assert disclose(9) == {"suppressed": True, "count": None}
    assert disclose(10) == {"suppressed": False, "count": 10}


def test_api(prepared, monkeypatch):
    import app.api as api
    _, output, _ = prepared
    monkeypatch.setattr(api, "DB", output / "clinical.duckdb")
    monkeypatch.setattr(api, "ensure_demo", lambda: None)
    client = TestClient(api.app)
    assert client.get("/health").json() == {"status": "ready"}
    assert client.post("/api/query", json={}).json()["qualifying"]["count"] == 35
    assert client.post("/api/query", json={"threshold": 99}).json()["qualifying"]["suppressed"]
    assert client.post("/api/query", json={"min_age": 70, "max_age": 20}).status_code == 422
    assert client.post("/api/query", json={"lab": "invalid"}).status_code == 422


def test_date_shift(prepared, tmp_path):
    _, output, _ = prepared
    assert shift(output / "clinical.duckdb", tmp_path / "shifted.duckdb")["unchanged"]


def test_bad_examples():
    assert all(case["passed"] for case in demonstrate())


def test_cohort_boundaries(tmp_path):
    data = tmp_path / "input"
    generate(data)
    contents = {
        "patients": [["Id", "BIRTHDATE"], ["a", "2002-06-15"], ["b", "2002-06-16"],
                     ["c", "1980-01-01"], ["d", "1980-01-01"], ["e", "1980-01-01"]],
        "conditions": [["PATIENT", "CODE", "DESCRIPTION", "START", "STOP"],
                       *[[p, "44054006", "Diabetes", "2025-01-01", ""] for p in "abcd"],
                       ["e", "44054006", "Other", "2025-01-01", ""]],
        "medications": [["PATIENT", "CODE", "DESCRIPTION", "START", "STOP"],
                        *[[p, "6809", "Metformin", "2020-06-15T23:00:00-05:00", ""] for p in "abcde"],
                        ["c", "6809", "Metformin", "2021-01-01", ""]],
        "observations": [["PATIENT", "CODE", "DATE", "VALUE", "UNITS"],
                         ["a", "4548-4", "2020-06-16", "5.8", "%"],
                         ["b", "4548-4", "2020-06-16", "8", "%"],
                         ["c", "4548-4", "2020-06-15T23:59:00Z", "9", "%"],
                         ["d", "4548-4", "2020-06-16", "5.7", "%"],
                         ["e", "4548-4", "2020-06-16", "9", "%"]],
    }
    for name, rows in contents.items():
        with (data / f"{name}.csv").open("w", newline="", encoding="utf-8") as stream:
            csv.writer(stream).writerows(rows)
    run(data, tmp_path / "out")
    result = counts(tmp_path / "out" / "clinical.duckdb")
    assert result == {"diagnosis": 4, "medication": 5, "both": 4,
                      "age_eligible": 3, "qualifying": 1}
