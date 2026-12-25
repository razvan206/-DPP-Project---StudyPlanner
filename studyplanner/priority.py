from datetime import date, timedelta

from studyplanner.settings import DEFAULT_WEIGHTS, normalize_weights, subject_multiplier

DAY_KEYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
TYPE_BONUSES = {"homework": 0, "project": 3, "exam": 5}
LEVEL_NAMES = {"critical": "Critica", "high": "Mare", "medium": "Medie", "low": "Mica"}
PINNED_SCORES = {"high": 70.0, "medium": 45.0, "low": 20.0}


def _minutes_available_until(deadline: date, availability: dict, today: date) -> int:
    if deadline < today:
        return 0

    total = 0
    current_day = today
    while current_day <= deadline:
        total += availability.get(DAY_KEYS[current_day.weekday()], 0)
        current_day += timedelta(days=1)
    return total


def days_left(task, today: date) -> int:
    return (task.deadline - today).days


def is_overdue(task, today: date) -> bool:
    return task.status != "done" and days_left(task, today) < 0


def factors(task, today: date, availability: dict) -> dict:
    remaining_days = max(0, days_left(task, today))
    urgency = max(0.0, min(1.0, 1 - remaining_days / 14))
    importance = max(0.0, min(1.0, task.points / 10))
    difficulty = max(0.0, min(1.0, task.difficulty / 5))

    if task.remaining_minutes <= 0:
        workload = 0.0
    else:
        available_minutes = _minutes_available_until(task.deadline, availability, today)
        workload = 1 - min(1.0, available_minutes / task.remaining_minutes)

    return {"U": urgency, "I": importance, "D": difficulty, "L": workload}


def auto_score(
    task,
    today: date,
    availability: dict | None = None,
    weights: dict | None = None,
    settings: dict | None = None,
) -> float:
    if availability is None:
        from studyplanner.settings import DEFAULT_AVAILABILITY

        availability = DEFAULT_AVAILABILITY

    if weights is None:
        weights = (settings or {}).get("weights")
    used_weights = normalize_weights(weights)
    task_factors = factors(task, today, availability)
    weighted_score = sum(task_factors[key] * used_weights[key] for key in DEFAULT_WEIGHTS) * 100
    multiplier = subject_multiplier(settings, task.subject)
    type_bonus = TYPE_BONUSES.get(task.task_type, 0)
    return round(max(0.0, min(100.0, weighted_score * multiplier + type_bonus)), 2)


def final_score(
    task,
    today: date,
    availability: dict | None = None,
    settings: dict | None = None,
) -> float:
    if task.status == "done":
        return 0.0
    if task.pinned_level is not None:
        return PINNED_SCORES[task.pinned_level]

    settings = settings or {}
    score = auto_score(
        task,
        today,
        availability,
        weights=settings.get("weights"),
        settings=settings,
    )
    score += 10 * task.manual_boost
    return round(max(0.0, min(100.0, score)), 2)


def level(score: float) -> str:
    if score >= 80:
        return LEVEL_NAMES["critical"]
    if score >= 60:
        return LEVEL_NAMES["high"]
    if score >= 35:
        return LEVEL_NAMES["medium"]
    return LEVEL_NAMES["low"]


def explain(
    task,
    today: date,
    availability: dict | None = None,
    settings: dict | None = None,
) -> dict:
    settings = settings or {}
    if availability is None:
        from studyplanner.settings import DEFAULT_AVAILABILITY

        availability = DEFAULT_AVAILABILITY

    task_factors = factors(task, today, availability)
    weights = normalize_weights(settings.get("weights"))
    contributions = {key: round(task_factors[key] * weights[key] * 100, 2) for key in weights}
    automatic = auto_score(task, today, availability, weights, settings)
    return {
        "factors": task_factors,
        "contributions": contributions,
        "type_bonus": TYPE_BONUSES.get(task.task_type, 0),
        "automatic_score": automatic,
        "final_score": final_score(task, today, availability, settings),
    }


def sort_by_priority(
    tasks: list,
    today: date,
    availability: dict | None = None,
    settings: dict | None = None,
) -> list:
    return sorted(
        tasks,
        key=lambda task: (
            -final_score(task, today, availability, settings),
            task.deadline,
            -task.difficulty,
            task.title.casefold(),
            task.id,
        ),
    )