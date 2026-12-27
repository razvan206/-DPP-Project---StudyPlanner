import main
from studyplanner import ui


def test_menu_accepts_study_plan_option(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda _: "8")

    assert ui.show_menu() == 8
    assert "8. genereaza planul saptamanal" in capsys.readouterr().out


def test_main_opens_plan_without_asking_for_a_task(monkeypatch):
    options = iter([8, 0])
    shown_plans = []

    monkeypatch.setattr(main, "load_tasks", lambda: [])
    monkeypatch.setattr(main.ui, "show_menu", lambda: next(options))
    monkeypatch.setattr(main.ui, "show_study_plan", shown_plans.append)

    main.main()

    assert shown_plans == [[]]


def test_console_plan_uses_saved_priority_settings(monkeypatch):
    saved_settings = {
        "weights": {"U": 0.4, "I": 0.2, "D": 0.2, "L": 0.2},
        "subject_multipliers": {"POO": 1.5},
    }
    received_settings = {}
    monkeypatch.setattr(ui.storage, "load_settings", lambda: saved_settings)
    monkeypatch.setattr(ui, "get_availability", lambda: {})

    def generate_plan(tasks, availability, settings, start):
        received_settings.update(settings)
        return {"days": [], "unallocated": []}

    monkeypatch.setattr(ui, "generate_plan", generate_plan)

    ui.show_study_plan([])

    assert received_settings == saved_settings
