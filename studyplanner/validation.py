import math
from datetime import date

from studyplanner.models import (
    MAX_DIFFICULTY,
    MAX_MANUAL_BOOST,
    MAX_POINTS,
    MIN_DIFFICULTY,
    MIN_MANUAL_BOOST,
    MIN_POINTS,
    MIN_REMAINING_MINUTES,
    TASK_TYPES,
    TYPE_FIELDS,
)

DETAIL_DATE_FIELDS = ["soft_deadline", "hard_deadline", "presentation_date"]

TYPE_NAMES = {
    int: "un numar intreg",
    float: "un numar",
    str: "un text",
    list: "o lista",
}


def check_points(value: float) -> None:
    if not MIN_POINTS <= value <= MAX_POINTS:
        raise ValueError(f"Punctele trebuie sa fie intre {MIN_POINTS} si {MAX_POINTS}.")


def check_difficulty(value: int) -> None:
    if not MIN_DIFFICULTY <= value <= MAX_DIFFICULTY:
        raise ValueError(f"Dificultatea trebuie sa fie intre {MIN_DIFFICULTY} si {MAX_DIFFICULTY}.")


def check_minutes(value: int) -> None:
    if value < MIN_REMAINING_MINUTES:
        raise ValueError(f"Minutele trebuie sa fie cel putin {MIN_REMAINING_MINUTES}.")


def check_manual_boost(value: int) -> None:
    if not MIN_MANUAL_BOOST <= value <= MAX_MANUAL_BOOST:
        raise ValueError(f"Ajustarea prioritatii trebuie sa fie intre {MIN_MANUAL_BOOST} si {MAX_MANUAL_BOOST}.")


def parse_text(text: str) -> str:
    value = text.strip()
    if not value:
        raise ValueError("Campul nu poate fi gol.")
    return value


def parse_task_type(text: str) -> str:
    value = text.strip().lower()
    if value not in TASK_TYPES:
        raise ValueError(f"Tipul trebuie sa fie unul dintre: {', '.join(TASK_TYPES)}.")
    return value


def parse_date(text: str) -> date:
    try:
        return date.fromisoformat(text.strip())
    except ValueError:
        raise ValueError("Data trebuie sa existe si sa aiba forma AAAA-LL-ZZ, de exemplu 2027-01-10.") from None


def parse_points(text: str) -> float:
    try:
        value = float(text.strip().replace(",", "."))
    except ValueError:
        raise ValueError("Punctele trebuie sa fie un numar, de exemplu 1.5.") from None
    check_points(value)
    return value


def parse_difficulty(text: str) -> int:
    try:
        value = int(text.strip())
    except ValueError:
        raise ValueError("Dificultatea trebuie sa fie un numar intreg.") from None
    check_difficulty(value)
    return value


def parse_minutes(text: str) -> int:
    try:
        value = int(text.strip())
    except ValueError:
        raise ValueError("Minutele trebuie sa fie un numar intreg.") from None
    check_minutes(value)
    return value


def has_type(value: object, expected: type) -> bool:
    if isinstance(value, bool):
        return expected is bool
    if expected is float:
        return isinstance(value, (int, float))
    return isinstance(value, expected)


def validate_details(task_type: str, details: dict) -> None:
    if task_type not in TYPE_FIELDS:
        raise ValueError(f"Tip necunoscut: {task_type}.")
    fields = TYPE_FIELDS[task_type]

    for name, value in details.items():
        if name not in fields:
            raise ValueError(f"Camp necunoscut pentru {task_type}: {name}.")

        expected = fields[name]
        if not has_type(value, expected):
            raise ValueError(f"Campul {name} trebuie sa fie {TYPE_NAMES[expected]}.")

        if expected in (int, float) and not (math.isfinite(value) and value >= 0):
            raise ValueError(f"Campul {name} nu poate fi negativ sau infinit.")

        if name in DETAIL_DATE_FIELDS and value:
            try:
                parse_date(value)
            except ValueError as error:
                raise ValueError(f"Campul {name}: {error}") from None
