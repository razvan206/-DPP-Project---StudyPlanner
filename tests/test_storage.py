import json
from datetime import date

import pytest
from studyplanner import storage
from studyplanner.models import CheckListItem, Task
from studyplanner.settings import DEFAULT_AVAILABILITY

def make_task(title, task_type):
    return Task(
        title=title,
        subject="poo",
        task_type=task_type,
        deadline=date(2027, 1, 10),
        points=5,
        difficulty=3,
        remaining_minutes=90
    )

#in fisierele vechi, examenele nu aveau campul checklist
def save_old_exam(file_path, details):
    exam = {
        "title": "examen poo",
        "subject": "poo",
        "task_type": "exam",
        "deadline": "2027-01-10",
        "points": 5,
        "difficulty": 3,
        "details": details
    }
    file_path.write_text(json.dumps([exam]), encoding="utf-8")

#tmp_path este un folder temporar separat pentru fiecare test
def test_load_missing_file(tmp_path):
    file_path = tmp_path / "tasks.json"
    assert storage.load_tasks(file_path) == []

def test_save_empty_list(tmp_path):
    file_path = tmp_path / "tasks.json"
    task = make_task("tema 1", "homework")
    storage.save_tasks([task], file_path)
    storage.save_tasks([], file_path)
    assert storage.load_json(file_path) == []
    assert storage.load_tasks(file_path) == []

def test_save_and_load_tasks(tmp_path):
    file_path = tmp_path / "data" / "tasks.json"
    homework = make_task("tema 1", "homework")
    project = make_task("proiect final", "project")
    project.details = {"classmates": ["ana", "alessia"]}
    storage.save_tasks([homework, project], file_path)
    assert storage.load_tasks(file_path) == [homework, project]

def test_failed_save_keeps_old_tasks(tmp_path, monkeypatch):
    file_path = tmp_path / "tasks.json"
    task = make_task("tema 1", "homework")
    storage.save_tasks([task], file_path)

    def failed_write(data, file, indent, ensure_ascii):
        file.write("[")
        raise OSError("nu mai este spatiu pe disc")

    monkeypatch.setattr(json, "dump", failed_write)
    with pytest.raises(OSError):
        storage.save_tasks([], file_path)
    assert storage.load_tasks(file_path) == [task]

def test_save_and_load_checklist(tmp_path):
    file_path = tmp_path / "tasks.json"
    task = make_task("tema 1", "homework")
    first = CheckListItem(name="parsare", done=True, done_date=date(2027, 1, 5), minutes=30)
    second = CheckListItem(name="teste", minutes=90)
    task.checklist = [first, second]
    storage.save_tasks([task], file_path)
    assert storage.load_tasks(file_path) == [task]

def test_load_task_without_checklist(tmp_path):
    file_path = tmp_path / "tasks.json"
    save_old_exam(file_path, {})
    tasks = storage.load_tasks(file_path)
    assert tasks[0].checklist == []

def test_load_old_chapters(tmp_path):
    file_path = tmp_path / "tasks.json"
    details = {"room": "a1", "chapters": ["clase", "mostenire"]}
    save_old_exam(file_path, details)
    tasks = storage.load_tasks(file_path)
    exam = tasks[0]
    assert exam.details == {"room": "a1"}
    assert len(exam.checklist) == 2
    assert exam.checklist[0].name == "clase"
    assert exam.checklist[1].name == "mostenire"

def test_load_exam_with_chapters_and_checklist(tmp_path):
    file_path = tmp_path / "tasks.json"
    exam = make_task("examen poo", "exam")
    exam.details = {"chapters": [" Clase ", "mostenire", "MOSTENIRE"]}
    first = CheckListItem(name="clase", done=True, done_date=date(2027, 1, 5))
    exam.checklist = [first]
    storage.save_tasks([exam], file_path)

    loaded = storage.load_tasks(file_path)[0]
    assert "chapters" not in loaded.details
    assert len(loaded.checklist) == 2
    assert loaded.checklist[0] == first
    assert loaded.checklist[1].name == "mostenire"

#pytest.raises verifica daca apare eroarea asteptata
@pytest.mark.parametrize("chapters", ["clase", [123], [" "]])
def test_invalid_chapters(tmp_path, chapters):
    file_path = tmp_path / "tasks.json"
    save_old_exam(file_path, {"chapters": chapters})
    with pytest.raises(ValueError):
        storage.load_tasks(file_path)

def test_invalid_json(tmp_path):
    file_path = tmp_path / "tasks.json"
    file_path.write_text("[", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        storage.load_tasks(file_path)

def test_json_is_not_a_list(tmp_path):
    file_path = tmp_path / "tasks.json"
    file_path.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        storage.load_tasks(file_path)

#verifica dacaa se returneaza None atunci cand utilizatorul nu are disponibilitatea salvata
def test_missing_availability(tmp_path):
    file_path = tmp_path / "availability.json"
    assert storage.load_availability(file_path) is None

#verifica daca disponibilitatea este salvata  si incarcatav corect din json
def test_save_and_load_availability(tmp_path):
    file_path = tmp_path / "data" / "availability.json"
    week = {"mon": 75, "tue": 0, "wed": 120, "thu": 60, "fri": 30, "sat": 90, "sun": 0}
    storage.save_availability(week, file_path)
    assert storage.load_availability(file_path) == week

#verifica daca valorile invalide sunt respinse fara sa se piarda preferintele vechi
def test_invalid_minutes_keep_saved_availability(tmp_path):
    file_path = tmp_path / "availability.json"
    week = dict.fromkeys(DEFAULT_AVAILABILITY, 0)
    storage.save_availability(week, file_path)
    for minutes in [-1, 1441, 15.5, "60", True]:
        invalid = week.copy()
        invalid["mon"] = minutes
        with pytest.raises(ValueError):
            storage.save_availability(invalid, file_path)
    assert storage.load_availability(file_path) == week

#verif daca apare o eroare atunci cand lipsesc zile din sapt
def test_incomplete_availability(tmp_path):
    file_path = tmp_path / "availability.json"
    file_path.write_text('{"mon": 60}', encoding="utf-8")
    with pytest.raises(ValueError):
        storage.load_availability(file_path)

def test_save_calendar(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "AVAILABILITY_FILE", tmp_path / "availability.json")
    weeks = {"2027-01-04": {"mon": [[600, 660]]}}
    storage.save_calendar(weeks, "mon", 60)
    assert storage.load_json(storage.calendar_file()) == weeks
    assert storage.load_availability()["mon"] == 60

    #o zi din afara planului se salveaza doar in calendar
    weeks["2027-01-11"] = {"mon": [[600, 690]]}
    storage.save_calendar(weeks, "mon", None)
    assert storage.load_json(storage.calendar_file()) == weeks
    assert storage.load_availability()["mon"] == 60

def test_failed_calendar_save_keeps_availability(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "AVAILABILITY_FILE", tmp_path / "availability.json")
    storage.save_availability(DEFAULT_AVAILABILITY)
    #un folder in locul fisierului impiedica salvarea intervalelor
    storage.calendar_file().mkdir()
    with pytest.raises(OSError):
        storage.save_calendar({}, "mon", 0)
    assert storage.load_availability() == DEFAULT_AVAILABILITY

def test_load_calendar_returns_empty_when_no_intervals_exist(tmp_path):
    assert storage.load_calendar(tmp_path / "calendar.json") == {}

def test_load_calendar_reads_weekly_time_intervals(tmp_path):
    file_path = tmp_path / "calendar.json"
    calendar = {"2027-01-04": {"mon": [[540, 600], [660, 720]]}}
    storage.save_json(calendar, file_path)

    assert storage.load_calendar(file_path) == calendar

def test_load_calendar_rejects_overlapping_intervals(tmp_path):
    file_path = tmp_path / "calendar.json"
    storage.save_json(
        {"2027-01-04": {"mon": [[540, 630], [600, 660]]}},
        file_path,
    )

    with pytest.raises(ValueError, match="interval invalid sau suprapus"):
        storage.load_calendar(file_path)
