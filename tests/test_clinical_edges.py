from datetime import date, timedelta
import csv

import duckdb
import pytest

from app.date_shifting import demonstrate
from app.dates import calendar_date
from app.normalization import lab_value, medication_name
from app.pipeline import run
from app.research import counts
from scripts.generate_demo import generate


@pytest.mark.parametrize("text,expected", [
    ("2020-01-01T00:10:00+14:00", date(2020, 1, 1)),
    ("2020-12-31T23:50:00-12:00", date(2020, 12, 31)),
    ("2000-02-29", date(2000, 2, 29)),
])
def test_written_calendar_date(text, expected):
    assert calendar_date(text) == expected


@pytest.mark.parametrize("text", ["1900-02-29", "2023-13-01", "2021-01-01T24:00:00", ""])
def test_invalid_date(text):
    with pytest.raises(ValueError):
        calendar_date(text)


@pytest.mark.parametrize("value,unit", [
    ("-1", "mmol/mol"), ("NaN", "%"), ("inf", "%"),
    ("0", "%"), ("101", "%"), ("5.7", "mg/dL"),
])
def test_invalid_lab(value, unit):
    with pytest.raises(ValueError):
        lab_value("4548-4", value, unit)


def test_lab_conversion_and_drug_codes():
    assert lab_value("4548-4", "48", "mmol/mol")[0] == pytest.approx(6.54304)
    assert lab_value("4548-4", "5.7", "percent") == (5.7, "%", True)
    assert medication_name("", "860978") == "metformin"
    assert medication_name("Other drug", "857004") == "other drug"


def test_shift_applies_to_every_date(tmp_path):
    generate(tmp_path / "data")
    run(tmp_path / "data", tmp_path / "out")
    original = tmp_path / "out" / "clinical.duckdb"
    shifted = tmp_path / "shifted.duckdb"
    result = demonstrate(original, shifted)
    assert result["unchanged"]
    assert counts(original) == counts(shifted)
    for table, fields in {
        "patients": ["birth"],
        "conditions": ["start_date", "stop_date"],
        "medications": ["start_date", "stop_date"],
        "observations": ["day"],
    }.items():
        columns = ", ".join(["person", *fields])
        def read(path):
            with duckdb.connect(str(path), read_only=True) as con:
                return con.execute(f"SELECT {columns} FROM {table} ORDER BY {columns}").fetchall()
        before, after = read(original), read(shifted)
        assert len(before) == len(after)
        for old, new in zip(before, after):
            assert old[0] == new[0]
            delta = timedelta(days=146097 * (1 + old[0] % 2))
            for a, b in zip(old[1:], new[1:]):
                assert b == (a + delta if a is not None else None)


def test_bad_csv_quoting_fails_explicitly(tmp_path):
    generate(tmp_path / "data")
    with (tmp_path / "data" / "observations.csv").open("a", encoding="utf-8") as stream:
        stream.write('"unterminated')
    with pytest.raises(ValueError, match="malformed CSV near logical row"):
        run(tmp_path / "data", tmp_path / "out")
