"""Aggregate clinical cohort calculations."""
from pathlib import Path
import duckdb

DEFAULT = dict(diagnosis="44054006", medication="metformin", lab="4548-4",
               threshold=5.7, lab_unit="%", min_age=18, max_age=9999, after=True,
               lab_from=None, lab_to=None)

# The first medication date is calculated before any lab filtering.
COHORT = """
WITH first_drug AS (
    SELECT person, min(start_date) AS first_day FROM medications
    WHERE drug = ? GROUP BY person
), diagnosed AS (
    SELECT DISTINCT person FROM conditions
    WHERE code = ? AND (? <> '44054006' OR lower(description) = 'diabetes')
), ages AS (
    SELECT p.person, d.first_day,
      year(d.first_day) - year(p.birth) -
        CASE WHEN strftime(d.first_day, '%m-%d') < strftime(p.birth, '%m-%d')
             THEN 1 ELSE 0 END AS age
    FROM patients p JOIN first_drug d USING(person)
), eligible AS (
    SELECT a.* FROM ages a JOIN diagnosed d USING(person)
    WHERE age BETWEEN ? AND ?
), qualifying AS (
    SELECT DISTINCT e.person FROM eligible e JOIN observations o USING(person)
    WHERE o.code = ? AND o.value > ? AND o.unit = ?
      AND (NOT ? OR o.day > e.first_day)
      AND (?::DATE IS NULL OR o.day >= ?::DATE)
      AND (?::DATE IS NULL OR o.day <= ?::DATE)
)
SELECT (SELECT count(*) FROM diagnosed),
       (SELECT count(*) FROM first_drug),
       (SELECT count(*) FROM ages JOIN diagnosed USING(person)),
       (SELECT count(*) FROM eligible),
       (SELECT count(*) FROM qualifying)
"""


def counts(db: Path, **options) -> dict:
    q = DEFAULT | options
    args = [q["medication"].strip().lower(), q["diagnosis"], q["diagnosis"],
            q["min_age"], q["max_age"], q["lab"], q["threshold"], q["lab_unit"].strip(),
            q["after"], q["lab_from"], q["lab_from"], q["lab_to"], q["lab_to"]]
    with duckdb.connect(str(db), read_only=True) as con:
        result = con.execute(COHORT, args).fetchone()
    return dict(zip(("diagnosis", "medication", "both", "age_eligible", "qualifying"), result))


def disclose(n: int) -> dict:
    return {"suppressed": n < 10, "count": None if n < 10 else n}


def research(db: Path) -> dict:
    return {key: disclose(value) for key, value in counts(db).items()}
