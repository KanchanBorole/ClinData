"""Generate fictional clinical rows. No source dataset is used."""
import csv
from pathlib import Path


def generate(folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    headers = {
        "patients": ["Id", "BIRTHDATE"],
        "conditions": ["PATIENT", "CODE", "DESCRIPTION", "START", "STOP"],
        "medications": ["PATIENT", "CODE", "DESCRIPTION", "START", "STOP"],
        "observations": ["PATIENT", "CODE", "DATE", "VALUE", "UNITS"],
    }
    records = {key: [] for key in headers}
    for i in range(60):
        person = f"fiction-{i:03}"
        records["patients"].append([person, "1980-06-15" if i < 52 else "2010-06-15"])
        if i < 48:
            records["conditions"].append([person, "44054006", "Diabetes", "2022-03-01", ""])
        records["medications"].append([person, "6809", "Metformin", "2020-06-15T23:30:00-05:00", ""])
        records["observations"].append([person, "4548-4", "2020-06-15T23:59:00Z", "8.0", "%"])
        records["observations"].append([person, "4548-4", "2020-07-01", "6.4" if i < 35 else "5.7", "%"])
    for key, header in headers.items():
        with (folder / f"{key}.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            writer.writerows(records[key])


if __name__ == "__main__":
    generate(Path("demo_data"))
