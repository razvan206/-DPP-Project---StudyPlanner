import json
from pathlib import Path
from tempfile import TemporaryDirectory
from studyplanner.models import Task
from studyplanner.settings import (
    DEFAULT_AVAILABILITY,
    default_settings,
    normalize_weights,
    subject_multiplier,
)
from studyplanner.tasks import add_item

TASKS_FILE = Path(__file__).resolve().parent.parent / "data" / "tasks.json"
AVAILABILITY_FILE = TASKS_FILE.parent / "availability.json"
SETTINGS_FILE = TASKS_FILE.parent / "settings.json"
MINUTES_PER_DAY = 24 * 60

def load_json(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)

def save_json(data, file_path):
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=file_path.parent) as folder:
        temp_path = Path(folder) / file_path.name
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4, ensure_ascii=False)
        temp_path.replace(file_path)

def save_tasks(tasks: list[Task], file_path: Path = TASKS_FILE) -> None:
    #salveaza toate task urile intr un fisier json
    data = []
    for task in tasks:
        data.append(task.model_dump(mode="json"))
    save_json(data, file_path)

#mutam capitolele din fisierele vechi in checklist
def move_chapters(task):
    chapters = task.details.pop("chapters")
    if not isinstance(chapters, list):
        raise ValueError("campul 'chapters' trebuie sa contina o lista de nume")

    names = {item.name.strip().lower() for item in task.checklist}
    for name in chapters:
        if not isinstance(name, str):
            raise ValueError("numele capitolului trebuie sa fie text")
        chapter = name.strip().lower()
        if chapter not in names:
            add_item(task, name)
            names.add(chapter)

def load_tasks(file_path: Path = TASKS_FILE) -> list[Task]:
    #la prima utilizare, fisierul nu exista inca
    if not file_path.exists():
        return []

    data = load_json(file_path)
    if not isinstance(data, list):
        raise ValueError("fisierul json trebuie sa contina o lista de task-uri")

    tasks = []
    for task_data in data:
        task = Task.model_validate(task_data)
        if task.task_type == "exam" and "chapters" in task.details:
            move_chapters(task)
        tasks.append(task)
    return tasks

def validate_availability(availability):
    if not isinstance(availability, dict) or availability.keys() != DEFAULT_AVAILABILITY.keys():
        raise ValueError("disponibilitatea trebuie sa contina toate cele 7 zile")
    for minutes in availability.values():
        if type(minutes) is not int or not 0 <= minutes <= MINUTES_PER_DAY:
            raise ValueError(f"minutele trebuie sa fie un numar intreg intre 0 si {MINUTES_PER_DAY}")

def save_availability(availability, file_path=None):
    if file_path is None:
        file_path = AVAILABILITY_FILE
    validate_availability(availability)
    save_json(availability, file_path)

def load_availability(file_path=None):
    if file_path is None:
        file_path = AVAILABILITY_FILE
    #o saptamana cu 0 minute in fiecare zi este tot o preferinta salvata
    if not file_path.exists():
        return None
    availability = load_json(file_path)
    validate_availability(availability)
    return availability

def calendar_file():
    return AVAILABILITY_FILE.with_name("availability_intervals.json")

def save_calendar(weeks, day, minutes):
    #minutele sunt None pentru zilele din afara planului
    previous = None
    if minutes is not None:
        previous = load_availability()
        if previous is None:
            availability = dict.fromkeys(DEFAULT_AVAILABILITY, 0)
        else:
            availability = previous.copy()
        availability[day] = minutes
        save_availability(availability)

    try:
        save_json(weeks, calendar_file())
    except (OSError, ValueError):
        #daca nu s au salvat orelle, refacem disponibilitatea de dinainte
        if previous is not None:
            save_availability(previous)
        elif minutes is not None:
            AVAILABILITY_FILE.unlink(missing_ok=True)
        raise

#validam setarile inainte sa fie folosite de planificator
def validate_settings(settings):
    if not isinstance(settings, dict):
        raise ValueError("setarile trebuie sa fie un obiect")

    unknown_keys = set(settings) - {"weights", "subject_multipliers"}
    if unknown_keys:
        raise ValueError("setarile contin campuri necunoscute")

    weights = settings.get("weights", {})
    if not isinstance(weights, dict):
        raise ValueError("ponderile trebuie sa fie un obiect")
    #normalizam ponderile ca suma lor sa fie 1
    normalized_weights = normalize_weights(weights)

    multipliers = settings.get("subject_multipliers", {})
    if not isinstance(multipliers, dict):
        raise ValueError("ponderile pe materii trebuie sa fie un obiect")

    validated_multipliers = {}
    #fiecare multiplicator trebuie sa fie un numar pozitiv
    for subject in multipliers:
        if not isinstance(subject, str) or not subject.strip():
            raise ValueError("numele materiei trebuie sa fie text")
        validated_multipliers[subject] = subject_multiplier(settings, subject)

    return {
        "weights": normalized_weights,
        "subject_multipliers": validated_multipliers,
    }

#salvam preferintele de prioritate separat de taskuri
def save_settings(settings, file_path=None):
    if file_path is None:
        file_path = SETTINGS_FILE
    save_json(validate_settings(settings), file_path)

def load_settings(file_path=None):
    if file_path is None:
        file_path = SETTINGS_FILE
    #la prima folosire nu exista fisier si luam valorile implicite
    if not file_path.exists():
        return default_settings()
    return validate_settings(load_json(file_path))
