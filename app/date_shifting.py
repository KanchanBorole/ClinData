"""Demonstration of calendar-preserving shifts on an analytical database copy."""
from pathlib import Path
import shutil
import duckdb
from app.research import counts, disclose


def demonstrate(source: Path, destination: Path) -> dict:
    if destination.exists():
        raise ValueError("Destination must be a new file")
    before = counts(source)["qualifying"]
    shutil.copyfile(source, destination)
    try:
        with duckdb.connect(str(destination)) as con:
            tables = {
                "patients": ["birth"],
                "conditions": ["start_date", "stop_date"],
                "medications": ["start_date", "stop_date"],
                "observations": ["day"],
            }
            for table, columns in tables.items():
                for col in columns:
                    if con.execute(f"SELECT count(*) FROM {table} WHERE year({col}) > 9199").fetchone()[0]:
                        raise ValueError("Date shift would exceed the supported calendar range")
            # Gregorian 400-year cycles contain exactly 146097 days. Using
            # whole cycles also preserves birthdays and age at first exposure.
            for table, columns in tables.items():
                assignments = ", ".join(
                    f"{col} = {col} + CAST(146097 * (1 + person % 2) AS INTEGER)"
                    for col in columns)
                con.execute(f"UPDATE {table} SET {assignments}")
        after = counts(destination)["qualifying"]
        return {"before": disclose(before), "after": disclose(after), "unchanged": before == after}
    except Exception:
        destination.unlink(missing_ok=True)
        raise
