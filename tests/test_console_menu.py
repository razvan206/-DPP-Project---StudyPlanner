from datetime import date
import main
from studyplanner import storage, ui
from studyplanner.models import Task, CheckListItem
from studyplanner.settings import DEFAULT_AVAILABILITY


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
def test_uncheck_reopens_task(monkeypatch):
    task = Task(title="tema", subject="poo", task_type="homework",
                deadline=date.today(), points=5, difficulty=3, status="done")
    first = CheckListItem(name="citire", minutes=30, done=True, done_date=date.today())
    second = CheckListItem(name="teste", minutes=90, done=True, done_date=date.today())
    task.checklist = [first, second]
    monkeypatch.setattr("builtins.input", lambda _: "2")
    ui.change_item([task], task, 1)

    assert task.status == "todo"
    assert not second.done
    assert second.done_date is None
    assert task.remaining_minutes == 90
    assert ui.progress_text(task) == "25%"

def test_delete_last_item(monkeypatch):
    task = Task(title="tema", subject="poo", task_type="homework",
                deadline=date.today(), points=5, difficulty=3, remaining_minutes=90)
    answers = iter(["1", "da", "1", "da"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))

    task.checklist = [CheckListItem(name="teste", minutes=90)]
    ui.change_item([task], task, 3)
    assert task.checklist == []
    assert task.remaining_minutes == 0

    task.remaining_minutes = 60
    task.checklist = [CheckListItem(name="citire")]
    ui.change_item([task], task, 3)
    assert task.checklist == []
    assert task.remaining_minutes == 60

#verif daca utilizatorul este intrebat o singura dataa despre disponibilitate
def test_plan_asks_for_availability_only_once(tmp_path, monkeypatch, capsys):
    file_path = tmp_path / "availability.json"
    monkeypatch.setattr(storage, "AVAILABILITY_FILE", file_path)
    answers = iter(["75", "0", "0", "0", "0", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))

    ui.show_study_plan([])
    ui.show_study_plan([])

    assert storage.load_availability()["mon"] == 75
    output = capsys.readouterr().out
    assert output.count("disponibil: 75 min") == 2
    assert output.count("timp pentru sesiuni complete: 60 min") == 2
    assert output.count("disponibil: 0 min") == 12

#verifica daca optiunea 9 permite  modificarea disponibilitatii
def test_edit_availability_from_menu(tmp_path, monkeypatch):
    file_path = tmp_path / "availability.json"
    monkeypatch.setattr(storage, "AVAILABILITY_FILE", file_path)
    monkeypatch.setattr(main, "load_tasks", lambda: [])
    storage.save_availability(DEFAULT_AVAILABILITY)
    answers = iter(["9", "abc", "-1", "1441", "45", "", "", "", "", "", "", "0"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))

    main.main()

    expected = DEFAULT_AVAILABILITY.copy()
    expected["mon"] = 45
    assert storage.load_availability() == expected

#verif daca anularea pastreaza preferintele vechi
def test_cancel_availability_changes(tmp_path, monkeypatch):
    file_path = tmp_path / "availability.json"
    monkeypatch.setattr(storage, "AVAILABILITY_FILE", file_path)
    storage.save_availability(DEFAULT_AVAILABILITY)
    answers = iter(["15", "q"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))

    ui.get_availability(edit=True)

    assert storage.load_availability() == DEFAULT_AVAILABILITY
