from datetime import date, timedelta
from pathlib import Path

from streamlit.testing.v1 import AppTest

import studyplanner.storage as storage
import studyplanner.web_state as web_state
from studyplanner.models import Task

PAGE_PATH = Path(__file__).resolve().parents[1] / "pages" / "4_Study_Plan.py"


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
