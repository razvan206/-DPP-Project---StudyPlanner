from datetime import date, timedelta

import pytest

from studyplanner.models import Task
from studyplanner.planner import day_key, generate_plan, minutes_available_until
from studyplanner.settings import DEFAULT_AVAILABILITY

TODAY = date(2027, 1, 4)


def make_task(**changes):
    values = {
        "title": "Tema POO",
        "subject": "POO",
        "task_type": "homework",
        "deadline": TODAY + timedelta(days=2),
        "points": 7,
        "difficulty": 4,
        "remaining_minutes": 120,
    }
    values.update(changes)
    return Task(**values)


def test_day_key_and_available_minutes_until_deadline():
    availability = {"mon": 60, "tue": 30, "wed": 90}
    assert day_key(TODAY) == "mon"
    assert minutes_available_until(TODAY + timedelta(days=2), availability, TODAY) == 180
    assert minutes_available_until(TODAY - timedelta(days=1), availability, TODAY) == 0


def test_empty_task_list_returns_empty_plan():
    plan = generate_plan([], DEFAULT_AVAILABILITY, {}, TODAY, days=2)
    assert len(plan["days"]) == 2
    assert all(day["blocks"] == [] for day in plan["days"])
    assert plan["unallocated"] == []


def test_zero_availability_keeps_work_unallocated():
    task = make_task()
    plan = generate_plan([task], {"mon": 0}, {}, TODAY, days=1)
    assert plan["days"][0]["blocks"] == []
    assert plan["unallocated"][0]["minutes_left"] == task.remaining_minutes


def test_plan_rounds_daily_capacity_down_to_full_blocks():
    task = make_task(remaining_minutes=120)
    plan = generate_plan([task], {"mon": 75}, {}, TODAY, days=1)
    assert sum(block["minutes"] for block in plan["days"][0]["blocks"]) == 60
    assert plan["days"][0]["capacity"] == 60
    assert plan["days"][0]["free_minutes"] == 0
    assert plan["unallocated"][0]["minutes_left"] == 60


def test_plan_places_tasks_inside_saved_time_intervals():
    first = make_task(title="Tema lunga", remaining_minutes=90)
    second = make_task(title="Tema scurta", remaining_minutes=30)
    calendar = {
        "2027-01-04": {
            "mon": [[540, 600], [660, 720]],
        }
    }

    plan = generate_plan(
        [first, second],
        {"mon": 120},
        {},
        TODAY,
        days=1,
        calendar=calendar,
    )

    assert plan["days"][0]["capacity"] == 120
    assert [
        (block["start_minute"], block["end_minute"])
        for block in plan["days"][0]["blocks"]
    ] == [(540, 570), (570, 600), (660, 690), (690, 720)]
    assert plan["days"][0]["blocks"][0]["task_id"] == first.id
    assert plan["days"][0]["blocks"][-1]["task_id"] == second.id
    assert plan["days"][0]["free_minutes"] == 0


def test_saved_empty_calendar_day_overrides_daily_availability():
    calendar = {"2027-01-04": {"mon": []}}

    plan = generate_plan(
        [make_task()],
        {"mon": 120},
        {},
        TODAY,
        days=1,
        calendar=calendar,
    )

    assert plan["days"][0]["capacity"] == 0
    assert plan["days"][0]["blocks"] == []
    assert plan["unallocated"][0]["minutes_left"] == 120


def test_missing_week_in_saved_calendar_does_not_repeat_weekly_availability():
    calendar = {"2027-01-04": {"mon": [[540, 600]]}}

    plan = generate_plan(
        [make_task()],
        {"mon": 120, "tue": 120},
        {},
        TODAY + timedelta(days=8),
        days=1,
        calendar=calendar,
    )

    assert plan["days"][0]["capacity"] == 0
    assert plan["days"][0]["blocks"] == []


def test_task_is_not_scheduled_after_its_deadline():
    task = make_task(deadline=TODAY, remaining_minutes=120)
    plan = generate_plan([task], {"mon": 60, "tue": 60}, {}, TODAY, days=2)
    assert all(day["date"] <= task.deadline for day in plan["days"] if day["blocks"])
    assert plan["unallocated"][0]["minutes_left"] == 60


def test_overdue_task_is_reported_but_not_scheduled():
    task = make_task(deadline=TODAY - timedelta(days=1))
    plan = generate_plan([task], DEFAULT_AVAILABILITY, {}, TODAY, days=3)
    assert all(day["blocks"] == [] for day in plan["days"])
    assert plan["unallocated"][0]["task_id"] == task.id


def test_completed_tasks_are_excluded():
    task = make_task(status="done")
    plan = generate_plan([task], DEFAULT_AVAILABILITY, {}, TODAY)
    assert all(day["blocks"] == [] for day in plan["days"])
    assert plan["unallocated"] == []


def test_plan_does_not_change_task_minutes():
    task = make_task()
    generate_plan([task], {"mon": 60}, {}, TODAY, days=1)
    assert task.remaining_minutes == 120


def test_equal_priority_tasks_use_the_same_order():
    first = make_task(title="Beta")
    second = make_task(title="Alpha")
    first_plan = generate_plan([first, second], {"mon": 30}, {}, TODAY, days=1)
    second_plan = generate_plan([second, first], {"mon": 30}, {}, TODAY, days=1)
    first_id = first_plan["days"][0]["blocks"][0]["task_id"]
    second_id = second_plan["days"][0]["blocks"][0]["task_id"]
    assert first_id == second_id == second.id


def test_zero_day_plan_reports_all_work_as_unallocated():
    task = make_task()
    plan = generate_plan([task], DEFAULT_AVAILABILITY, {}, TODAY, days=0)
    assert plan["days"] == []
    assert plan["unallocated"][0]["minutes_left"] == task.remaining_minutes


def test_negative_number_of_days_is_rejected():
    with pytest.raises(ValueError):
        generate_plan([], DEFAULT_AVAILABILITY, {}, TODAY, days=-1)