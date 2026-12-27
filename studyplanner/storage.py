import json
from pathlib import Path
from tempfile import TemporaryDirectory
from studyplanner.models import Task
from studyplanner.settings import DEFAULT_AVAILABILITY
from studyplanner.tasks import add_item

TASKS_FILE = Path(__file__).resolve().parent.parent / "data" / "tasks.json"
AVAILABILITY_FILE = TASKS_FILE.parent / "availability.json"
MINUTES_PER_DAY = 24 * 60

def save_json(data, file_path):
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=file_path.parent) as folder:
        temp_path = Path(folder) / file_path.name
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4, ensure_ascii=False)
        temp_path.replace(file_path)

def save_tasks(tasks: list[Task], file_path: Path = TASKS_FILE) -> None:
    # salveaza toate task urile intr un fisier json
    data = []
    for task in tasks:
        data.append(task.model_dump(mode="json"))
    save_json(data, file_path)

def load_tasks(file_path: Path = TASKS_FILE) -> list[Task]:
    # la prima utilizare, fisierul nu exista inca
    if not file_path.exists():
        return []

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, list):
        raise ValueError("fisierul json trebuie sa contina o lista de task-uri")

    tasks = []
    for task_data in data:
        task = Task.model_validate(task_data)

        # mutam capitolele din fisierele vechi in checklist
        if task.task_type == "exam" and "chapters" in task.details:
            chapters = task.details.pop("chapters")
            if not isinstance(chapters, list):
                raise ValueError("campul 'chapters' trebuie sa contina o lista de nume")
            names = []
            for item in task.checklist:
                names.append(item.name.strip().lower())
            for name in chapters:
                if not isinstance(name, str):
                    raise ValueError("numele capitolului trebuie sa fie text")
                chapter = name.strip().lower()
                if chapter not in names:
                    add_item(task, name)
                    names.append(chapter)

        tasks.append(task)
    return tasks

def validate_availability(availability):
    if not isinstance(availability, dict) or availability.keys() != DEFAULT_AVAILABILITY.keys():
        raise ValueError("disponibilitatea trebuie sa contina toate cele 7 zile")
    for day in availability:
        minutes = availability[day]
        if type(minutes) is not int or minutes < 0 or minutes > MINUTES_PER_DAY:
            raise ValueError(f"minutele trebuie sa fie un numar intreg intre 0 si {MINUTES_PER_DAY}")

def save_availability(availability, file_path=None):
    if file_path is None:
        file_path = AVAILABILITY_FILE
    validate_availability(availability)
    save_json(availability, file_path)

def load_availability(file_path=None):
    if file_path is None:
        file_path = AVAILABILITY_FILE
    # o saptamana cu 0 minute in fiecare zi este tot o preferinta salvata
    if not file_path.exists():
        return None
    with open(file_path, "r", encoding="utf-8") as file:
        availability = json.load(file)
    validate_availability(availability)
    return availability
