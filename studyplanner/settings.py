import math

DEFAULT_WEIGHTS = {"U": 0.35, "I": 0.25, "D": 0.15, "L": 0.25}
DEFAULT_AVAILABILITY = {
    "mon": 120,
    "tue": 90,
    "wed": 0,
    "thu": 120,
    "fri": 60,
    "sat": 240,
    "sun": 180,
}


def default_settings() -> dict:
    #cream setari noi ca sa nu schimbam valorile implicite
    return {
        "weights": DEFAULT_WEIGHTS.copy(),
        "subject_multipliers": {},
    }


def normalize_weights(weights: dict | None = None) -> dict:
    #valorile care lipsesc raman la setarea implicita
    values = DEFAULT_WEIGHTS.copy()
    if weights is not None:
        unknown_names = set(weights) - set(DEFAULT_WEIGHTS)
        if unknown_names:
            raise ValueError(f"Ponderi necunoscute: {', '.join(sorted(unknown_names))}.")
        for name in DEFAULT_WEIGHTS:
            if name in weights:
                values[name] = weights[name]

    for name in DEFAULT_WEIGHTS:
        value = values[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"Ponderea {name} trebuie sa fie un numar.")
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"Ponderea {name} trebuie sa fie pozitiva.")

    total = sum(values.values())
    if total == 0:
        raise ValueError("Cel putin o pondere trebuie sa fie mai mare decat 0.")

    #impartim la total ca suma sa fie 1
    return {name: values[name] / total for name in DEFAULT_WEIGHTS}


def subject_multiplier(settings: dict | None, subject: str) -> float:
    if not settings:
        return 1.0
    multipliers = settings.get("subject_multipliers", {})
    #materiile fara setare folosesc ponderea normala
    value = multipliers.get(subject, 1.0)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Ponderea materiei {subject} trebuie sa fie un numar.")
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"Ponderea materiei {subject} trebuie sa fie mai mare decat 0.")
    return float(value)