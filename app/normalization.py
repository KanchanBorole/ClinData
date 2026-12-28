"""Clinical label and laboratory normalization rules."""
import math
import re

# RxNorm concepts checked against metformin product descriptions.
METFORMIN_CODES = frozenset({"6809", "860975", "860978", "860981", "861004", "861007", "861010"})


def medication_name(description: str, code: str) -> str:
    name = " ".join((description or "").lower().split())
    negated = re.search(r"\b(?:non[- ]?|without |no )metformin\b|\bmetformin[- ]?free\b", name)
    if negated:
        if code in METFORMIN_CODES:
            raise ValueError("medication_conflict")
        return name
    # Known RxNorm ingredient and common metformin product concepts.
    if code in METFORMIN_CODES or re.search(r"\bmetformin\b", name):
        return "metformin"
    if not name:
        raise ValueError("missing_value")
    return name


def lab_value(code: str, value: str, unit: str) -> tuple[float, str, bool]:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("invalid_value") from exc
    if not math.isfinite(number):
        raise ValueError("invalid_value")
    unit = (unit or "").strip()
    if not unit:
        raise ValueError("missing_value")
    if code == "4548-4":
        if unit == "%" or unit.lower() in {"percent", "percentage"}:
            if not 0 < number <= 100:
                raise ValueError("invalid_value")
            return number, "%", unit != "%"
        if unit in {"mmol/mol", "mmol / mol"}:
            if number < 0:
                raise ValueError("invalid_value")
            number = number * 0.09148 + 2.152
            if not 0 < number <= 100:
                raise ValueError("invalid_value")
            return number, "%", True
        raise ValueError("unsupported_unit")
    return number, unit, False
