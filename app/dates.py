"""Calendar-date parsing without timezone conversion."""
from datetime import date, datetime
import re


def calendar_date(value: str, optional: bool = False) -> date | None:
    value = (value or "").strip()
    if not value and optional:
        return None
    # Validate the entire timestamp, then retain the date as written.
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?(?:Z|[+-]\d{2}:?\d{2})?)?", value):
        raise ValueError("invalid_date")
    try:
        if len(value) == 10:
            return date.fromisoformat(value)
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError as exc:
        raise ValueError("invalid_date") from exc


def age_on(birth: date, on: date) -> int:
    return on.year - birth.year - ((on.month, on.day) < (birth.month, birth.day))
