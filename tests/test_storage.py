import json
from datetime import date
import pytest
from studyplanner.models import CheckListItem, Task
from studyplanner.storage import load_tasks, save_tasks, load_availability, save_availability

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
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump([exam], file)

#tmp_path este un folder temporar separat pentru fiecare test
def test_load_missing_file(tmp_path):
    file_path = tmp_path / "tasks.json"
    tasks = load_tasks(file_path)
    assert tasks == []

def test_save_empty_list(tmp_path):
    file_path = tmp_path / "tasks.json"
    task = make_task("tema 1", "homework")
    save_tasks([task], file_path)
    save_tasks([], file_path)
    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)
    assert data == []
    tasks = load_tasks(file_path)
    assert tasks == []

def test_save_and_load_tasks(tmp_path):
    file_path = tmp_path / "data" / "tasks.json"
    homework = make_task("tema 1", "homework")
    project = make_task("proiect final", "project")
    project.details = {"classmates": ["ana", "alessia"]}
    save_tasks([homework, project], file_path)
    tasks = load_tasks(file_path)
    assert len(tasks) == 2
    assert tasks[0] == homework
    assert tasks[1] == project

def test_failed_save_keeps_old_tasks(tmp_path, monkeypatch):
    file_path = tmp_path / "tasks.json"
    task = make_task("tema 1", "homework")
    save_tasks([task], file_path)

    def failed_write(data, file, indent, ensure_ascii):
        file.write("[")
        raise OSError("nu mai este spatiu pe disc")

    monkeypatch.setattr(json, "dump", failed_write)
    with pytest.raises(OSError):
        save_tasks([], file_path)
    assert load_tasks(file_path) == [task]

def test_save_and_load_checklist(tmp_path):
    file_path = tmp_path / "tasks.json"
    task = make_task("tema 1", "homework")
    first = CheckListItem(name="parsare", done=True, done_date=date(2027, 1, 5), minutes=30)
    second = CheckListItem(name="teste", minutes=90)
    task.checklist = [first, second]
    save_tasks([task], file_path)
    tasks = load_tasks(file_path)
    assert tasks[0].id == task.id
    assert tasks[0].checklist == [first, second]

def test_load_task_without_checklist(tmp_path):
    file_path = tmp_path / "tasks.json"
    save_old_exam(file_path, {})
    tasks = load_tasks(file_path)
    assert tasks[0].checklist == []

def test_load_old_chapters(tmp_path):
    file_path = tmp_path / "tasks.json"
    details = {"room": "a1", "chapters": ["clase", "mostenire"]}
    save_old_exam(file_path, details)
    tasks = load_tasks(file_path)
    exam = tasks[0]
    assert exam.details == {"room": "a1"}
    assert len(exam.checklist) == 2
    assert exam.checklist[0].name == "clase"
    assert exam.checklist[1].name == "mostenire"

def test_load_exam_with_chapters_and_checklist(tmp_path):
    file_path = tmp_path / "tasks.json"
    exam = make_task("examen poo", "exam")
    exam.details = {"chapters": [" Clase ", "mostenire"]}
    first = CheckListItem(name="clase", done=True, done_date=date(2027, 1, 5))
    exam.checklist = [first]
    save_tasks([exam], file_path)

    loaded = load_tasks(file_path)[0]
    assert "chapters" not in loaded.details
    assert len(loaded.checklist) == 2
    assert loaded.checklist[0] == first
    assert loaded.checklist[1].name == "mostenire"

#pytest.raises verifica daca apare eroarea asteptata
def test_chapters_not_a_list(tmp_path):
    file_path = tmp_path / "tasks.json"
    save_old_exam(file_path, {"chapters": "clase"})
    with pytest.raises(ValueError):
        load_tasks(file_path)

def test_chapter_not_text(tmp_path):
    file_path = tmp_path / "tasks.json"
    save_old_exam(file_path, {"chapters": [123]})
    with pytest.raises(ValueError):
        load_tasks(file_path)

def test_empty_chapter_name(tmp_path):
    file_path = tmp_path / "tasks.json"
    save_old_exam(file_path, {"chapters": [" "]})
    with pytest.raises(ValueError):
        load_tasks(file_path)

def test_invalid_json(tmp_path):
    file_path = tmp_path / "tasks.json"
    with open(file_path, "w", encoding="utf-8") as file:
        file.write("[")
    with pytest.raises(json.JSONDecodeError):
        load_tasks(file_path)

def test_json_is_not_a_list(tmp_path):
    file_path = tmp_path / "tasks.json"
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump({}, file)
    with pytest.raises(ValueError):
        load_tasks(file_path)

#verifica dacaa se returneaza None atunci cand utilizatorul nu are disponibilitatea salvata
def test_missing_availability(tmp_path):
    file_path = tmp_path / "availability.json"
    assert load_availability(file_path) is None

#verifica daca disponibilitatea este salvata  si incarcatav corect din json
def test_save_and_load_availability(tmp_path):
    file_path = tmp_path / "data" / "availability.json"
    week = {"mon": 75, "tue": 0, "wed": 120, "thu": 60, "fri": 30, "sat": 90, "sun": 0}
    save_availability(week, file_path)
    assert load_availability(file_path) == week

#verifica daca valorile invalide sunt respinse fara sa se piarda preferintele vechi
def test_invalid_minutes_keep_saved_availability(tmp_path):
    file_path = tmp_path / "availability.json"
    week = {"mon": 0, "tue": 0, "wed": 0, "thu": 0, "fri": 0, "sat": 0, "sun": 0}
    save_availability(week, file_path)
    for minutes in [-1, 1441, 15.5, "60", True]:
        invalid = week.copy()
        invalid["mon"] = minutes
        with pytest.raises(ValueError):
            save_availability(invalid, file_path)
    assert load_availability(file_path) == week

#verif daca apare o eroare atunci cand lipsesc zile din sapt
def test_incomplete_availability(tmp_path):
    file_path = tmp_path / "availability.json"
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump({"mon": 60}, file)
    with pytest.raises(ValueError):
        load_availability(file_path)
