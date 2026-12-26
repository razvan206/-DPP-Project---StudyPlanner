from datetime import date, timedelta

from studyplanner.models import BLOCK_MINUTES, Task
from studyplanner.priority import sort_by_priority
from studyplanner.settings import DEFAULT_AVAILABILITY

DAY_KEYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def day_key(day: date) -> str:
    #transformam ziua in cheia folosita de disponibilitate
    return DAY_KEYS[day.weekday()]


def minutes_available_until(deadline: date, availability: dict, today: date) -> int:
    if deadline < today:
        return 0

    #luam in calcul si ziua deadlineului
    total = 0
    current_day = today
    while current_day <= deadline:
        total += availability.get(day_key(current_day), 0)
        current_day += timedelta(days=1)
    return total


def generate_plan(
    tasks: list[Task],
    availability: dict | None,
    settings: dict | None,
    start: date,
    days: int = 7,
) -> dict:
    if days < 0:
        raise ValueError("Numarul de zile nu poate fi negativ.")

    if availability is None:
        availability = DEFAULT_AVAILABILITY
    settings = settings or {}

    #tinem minutele ramase separat ca sa nu schimbam taskurile
    remaining = {
        task.id: task.remaining_minutes
        for task in tasks
        if task.status == "todo" and task.remaining_minutes > 0
    }
    plan_days = []

    for offset in range(days):
        current_day = start + timedelta(days=offset)
        daily_capacity = max(0, availability.get(day_key(current_day), 0))
        capacity = daily_capacity // BLOCK_MINUTES * BLOCK_MINUTES
        blocks = []

        #pastram doar taskurile neterminate care nu au trecut de termen
        candidates = [
            task
            for task in tasks
            if task.id in remaining
            and remaining[task.id] >= BLOCK_MINUTES
            and task.deadline >= current_day
        ]
        candidates = sort_by_priority(candidates, current_day, availability, settings)

        for task in candidates:
            while capacity >= BLOCK_MINUTES and remaining[task.id] >= BLOCK_MINUTES:
                blocks.append(
                    {
                        "task_id": task.id,
                        "title": task.title,
                        "subject": task.subject,
                        "minutes": BLOCK_MINUTES,
                    }
                )
                remaining[task.id] -= BLOCK_MINUTES
                capacity -= BLOCK_MINUTES
            if capacity < BLOCK_MINUTES:
                break

        plan_days.append(
            {
                "date": current_day,
                "capacity": daily_capacity // BLOCK_MINUTES * BLOCK_MINUTES,
                "blocks": blocks,
                "free_minutes": capacity,
            }
        )

    unallocated = []
    for task in tasks:
        minutes_left = remaining.get(task.id, 0)
        if minutes_left > 0:
            unallocated.append(
                {
                    "task_id": task.id,
                    "title": task.title,
                    "minutes_left": minutes_left,
                    "deadline": task.deadline,
                }
            )

    unallocated.sort(
        key=lambda item: (
            item["deadline"],
            item["title"].casefold(),
            item["task_id"],
        )
    )
    return {"days": plan_days, "unallocated": unallocated}