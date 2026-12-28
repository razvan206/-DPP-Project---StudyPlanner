from datetime import date, timedelta

from studyplanner.models import BLOCK_MINUTES, Task
from studyplanner.priority import sort_by_priority
from studyplanner.settings import DEFAULT_AVAILABILITY

DAY_KEYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def day_key(day: date) -> str:
    #obtinem prescurtarea zilei pentru disponibilitate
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


def calendar_intervals(calendar: dict, current_day: date) -> list[list[int]] | None:
    #daca nu exista calendar folosim disponibilitatea veche pe minute
    if not calendar:
        return None
    monday = current_day - timedelta(days=current_day.weekday())
    week = calendar.get(monday.isoformat())
    #o saptamana salvata fara intervale inseamna ca ziua e libera
    if week is None:
        return []
    return week.get(day_key(current_day), [])


def available_slots(
    current_day: date,
    availability: dict,
    calendar: dict | None,
) -> list[tuple[int | None, int | None]]:
    intervals = (
        calendar_intervals(calendar, current_day)
        if calendar is not None
        else None
    )
    if intervals is None:
        minutes = max(0, availability.get(day_key(current_day), 0))
        capacity = minutes // BLOCK_MINUTES * BLOCK_MINUTES
        return [(None, None)] * (capacity // BLOCK_MINUTES)

    #impartim intervalele salvate in sesiuni complete de 30 de minute
    slots = []
    for start, end in intervals:
        for slot_start in range(start, end - BLOCK_MINUTES + 1, BLOCK_MINUTES):
            slots.append((slot_start, slot_start + BLOCK_MINUTES))
    return slots


def generate_plan(
    tasks: list[Task],
    availability: dict | None,
    settings: dict | None,
    start: date,
    days: int = 7,
    calendar: dict | None = None,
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
        slots = available_slots(current_day, availability, calendar)
        daily_capacity = len(slots) * BLOCK_MINUTES
        capacity = daily_capacity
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
            while slots and remaining[task.id] >= BLOCK_MINUTES:
                #luam urmatorul interval liber si il dam taskului curent
                slot_start, slot_end = slots.pop(0)
                blocks.append(
                    {
                        "task_id": task.id,
                        "title": task.title,
                        "subject": task.subject,
                        "minutes": BLOCK_MINUTES,
                        "start_minute": slot_start,
                        "end_minute": slot_end,
                    }
                )
                remaining[task.id] -= BLOCK_MINUTES
                capacity -= BLOCK_MINUTES
            if not slots:
                break

        plan_days.append(
            {
                "date": current_day,
                "capacity": daily_capacity,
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