from datetime import date, timedelta
from pathlib import Path

from streamlit.testing.v1 import AppTest

import studyplanner.storage as storage
import studyplanner.web_state as web_state
import studyplanner.planner as planner
from studyplanner.planner import DAY_KEYS, day_key
from studyplanner.models import Task

PAGE_PATH = Path(__file__).resolve().parents[1] / "pages" / "3_Study_Plan.py"


def make_task(title, deadline, remaining_minutes):
    return Task(
        title=title,
        subject="POO",
        task_type="homework",
        deadline=deadline,
        points=7,
        difficulty=4,
        remaining_minutes=remaining_minutes,
    )


def test_study_plan_page_shows_chart_unallocated_work_and_download(monkeypatch):
    today = date.today()
    tasks = [
        make_task("Tema curenta", today + timedelta(days=2), 30),
        make_task("Tema intarziata", today - timedelta(days=1), 60),
    ]
    monkeypatch.setattr(storage, "load_tasks", lambda: tasks)
    monkeypatch.setattr(storage, "load_calendar", lambda: {})
    monkeypatch.setattr(
        web_state,
        "get_availability",
        lambda: {
            "mon": 60,
            "tue": 60,
            "wed": 60,
            "thu": 60,
            "fri": 60,
            "sat": 60,
            "sun": 60,
        },
    )

    page = AppTest.from_file(str(PAGE_PATH)).run()
    assert not page.exception

    page.button[0].click().run()

    assert not page.exception
    assert any(
        item.value == "Cum se imparte timpul"
        for item in page.subheader
    )
    assert any("Tema intarziata" in item.value for item in page.markdown)
    assert len(page.download_button) == 1


def test_study_plan_page_updates_daily_progress_when_session_is_checked(monkeypatch):
    task = make_task("Tema curenta", date.today() + timedelta(days=2), 120)
    monkeypatch.setattr(storage, "load_tasks", lambda: [task])
    monkeypatch.setattr(storage, "load_calendar", lambda: {})
    monkeypatch.setattr(
        web_state,
        "get_availability",
        lambda: {
            "mon": 60,
            "tue": 60,
            "wed": 60,
            "thu": 60,
            "fri": 60,
            "sat": 60,
            "sun": 60,
        },
    )

    page = AppTest.from_file(str(PAGE_PATH)).run()
    page.button[0].click().run()

    assert not page.exception
    assert any(
        "Timp ocupat din timpul disponibil" in item.value
        for item in page.markdown
    )
    assert any(
        "ocupat 60 min | libere 0 min" in item.value
        for item in page.caption
    )
    assert any("Sesiuni terminate" in item.value for item in page.markdown)
    assert page.progress[1].value == 0
    assert page.progress[3].value == 0
    assert len(page.checkbox) == 2

    page.checkbox[0].check().run()

    assert not page.exception
    assert page.progress[1].value == 100
    assert page.progress[3].value == 0


def test_study_plan_page_displays_saved_session_time_range(monkeypatch):
    today = date.today()
    task = make_task("Tema curenta", today + timedelta(days=1), 60)
    monday = today - timedelta(days=today.weekday())
    week = {day: [] for day in DAY_KEYS}
    week[day_key(today)] = [[540, 600]]
    monkeypatch.setattr(storage, "load_tasks", lambda: [task])
    monkeypatch.setattr(storage, "load_calendar", lambda: {monday.isoformat(): week})
    monkeypatch.setattr(
        web_state,
        "get_availability",
        lambda: dict.fromkeys(DAY_KEYS, 60),
    )

    page = AppTest.from_file(str(PAGE_PATH)).run()
    page.button[0].click().run()

    assert not page.exception
    assert any("09:00 - 10:00" in item.value for item in page.caption)
    assert any("Sesiunea 1: POO" in item.value for item in page.markdown)


def test_study_plan_page_uses_saved_priority_settings(monkeypatch):
    task = make_task("Tema curenta", date.today() + timedelta(days=2), 30)
    saved_settings = {
        "weights": {"U": 0.4, "I": 0.2, "D": 0.2, "L": 0.2},
        "subject_multipliers": {"POO": 1.5},
    }
    received_settings = {}
    original_generate_plan = planner.generate_plan
    monkeypatch.setattr(storage, "load_tasks", lambda: [task])
    monkeypatch.setattr(storage, "load_calendar", lambda: {})
    monkeypatch.setattr(storage, "load_settings", lambda: saved_settings)
    monkeypatch.setattr(
        web_state,
        "get_availability",
        lambda: {
            "mon": 60,
            "tue": 60,
            "wed": 60,
            "thu": 60,
            "fri": 60,
            "sat": 60,
            "sun": 60,
        },
    )

    def generate_plan_with_capture(
        tasks,
        availability,
        settings,
        start,
        days=7,
        calendar=None,
    ):
        received_settings.update(settings)
        return original_generate_plan(
            tasks,
            availability,
            settings,
            start,
            days,
            calendar,
        )

    monkeypatch.setattr(planner, "generate_plan", generate_plan_with_capture)
    page = AppTest.from_file(str(PAGE_PATH)).run()
    page.button[0].click().run()

    assert not page.exception
    assert received_settings == saved_settings
