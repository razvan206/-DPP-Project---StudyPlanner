from pathlib import Path
from types import SimpleNamespace

from streamlit.testing.v1 import AppTest

import studyplanner.storage as storage
from studyplanner.settings import default_settings

PAGE_PATH = Path(__file__).resolve().parents[1] / "pages" / "4_Settings.py"


def click_button(page, label):
    next(button for button in page.button if button.label == label).click().run()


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
    monkeypatch.setattr(storage, "load_settings", default_settings)
    monkeypatch.setattr(storage, "load_tasks", lambda: [])

    page = AppTest.from_file(str(PAGE_PATH)).run()

    assert not page.exception
    assert [widget.value for widget in page.number_input] == list(
        saved_availability.values()
    )


def test_settings_page_saves_updated_availability(monkeypatch):
    saved = {}
    monkeypatch.setattr(storage, "load_availability", lambda: None)
    monkeypatch.setattr(storage, "load_settings", default_settings)
    monkeypatch.setattr(storage, "load_tasks", lambda: [])
    monkeypatch.setattr(
        storage,
        "save_availability",
        lambda availability: saved.update(availability),
    )

    page = AppTest.from_file(str(PAGE_PATH)).run()
    page.number_input[0].set_value(180)
    click_button(page, "Salveaza disponibilitatea")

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


def test_settings_page_saves_normalized_weights_and_subject_multiplier(monkeypatch):
    saved_settings = {}
    monkeypatch.setattr(storage, "load_availability", lambda: None)
    monkeypatch.setattr(storage, "load_settings", default_settings)
    monkeypatch.setattr(
        storage,
        "load_tasks",
        lambda: [SimpleNamespace(subject="POO")],
    )
    monkeypatch.setattr(
        storage,
        "save_settings",
        lambda settings: saved_settings.update(settings),
    )

    page = AppTest.from_file(str(PAGE_PATH)).run()
    for label, value in (
        ("Urgenta", 0.8),
        ("Importanta", 0.2),
        ("Dificultate", 0.0),
        ("Lipsa de timp", 0.0),
        ("POO", 1.5),
    ):
        next(slider for slider in page.slider if slider.label == label).set_value(
            value
        )

    click_button(page, "Salveaza setarile prioritatii")

    assert not page.exception
    assert saved_settings["weights"] == {
        "U": 0.8,
        "I": 0.2,
        "D": 0.0,
        "L": 0.0,
    }
    assert saved_settings["subject_multipliers"] == {"POO": 1.5}
    assert any(
        "Setarile prioritatii au fost salvate." in item.value
        for item in page.success
    )


def test_settings_page_reset_restores_priority_defaults(monkeypatch):
    stored_settings = {
        "weights": {"U": 0.1, "I": 0.2, "D": 0.3, "L": 0.4},
        "subject_multipliers": {"POO": 1.8},
    }
    saved_settings = {}
    monkeypatch.setattr(storage, "load_availability", lambda: None)
    monkeypatch.setattr(storage, "load_settings", lambda: stored_settings)
    monkeypatch.setattr(
        storage,
        "load_tasks",
        lambda: [SimpleNamespace(subject="POO")],
    )

    def save_settings(settings):
        stored_settings.clear()
        stored_settings.update(settings)
        saved_settings.update(settings)

    monkeypatch.setattr(
        storage,
        "save_settings",
        save_settings,
    )

    page = AppTest.from_file(str(PAGE_PATH)).run()
    click_button(page, "Revino la valorile implicite")

    assert not page.exception
    assert saved_settings == default_settings()
    slider_values = {slider.label: slider.value for slider in page.slider}
    assert slider_values["Urgenta"] == 0.35
    assert slider_values["POO"] == 1.0
    assert any(
        "Ponderile si multiplicatorii au revenit la valorile implicite."
        in item.value
        for item in page.success
    )
