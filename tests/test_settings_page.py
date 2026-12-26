from pathlib import Path

from streamlit.testing.v1 import AppTest

import studyplanner.storage as storage

PAGE_PATH = Path(__file__).resolve().parents[1] / "pages" / "6_Settings.py"


def test_settings_page_shows_saved_availability(monkeypatch):
    saved_availability = {
        "mon": 30,
        "tue": 60,
        "wed": 90,
        "thu": 120,
        "fri": 150,
        "sat": 180,
        "sun": 210,
    }
    monkeypatch.setattr(
        storage,
        "load_availability",
        lambda: saved_availability,
    )

    page = AppTest.from_file(str(PAGE_PATH)).run()

    assert not page.exception
    assert [widget.value for widget in page.number_input] == list(
        saved_availability.values()
    )


def test_settings_page_saves_updated_availability(monkeypatch):
    saved = {}
    monkeypatch.setattr(storage, "load_availability", lambda: None)
    monkeypatch.setattr(
        storage,
        "save_availability",
        lambda availability: saved.update(availability),
    )

    page = AppTest.from_file(str(PAGE_PATH)).run()
    page.number_input[0].set_value(180)
    page.button[0].click().run()

    assert not page.exception
    assert saved == {
        "mon": 180,
        "tue": 90,
        "wed": 0,
        "thu": 120,
        "fri": 60,
        "sat": 240,
        "sun": 180,
    }
    assert any("Disponibilitatea a fost salvata." in item.value for item in page.success)
