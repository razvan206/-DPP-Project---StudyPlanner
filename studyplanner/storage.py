import json
from pathlib import Path
from studyplanner.models import Task
from studyplanner.tasks import add_item

TASKS_FILE = Path(__file__).resolve().parent.parent / "data" / "tasks.json"

def save_tasks(tasks: list[Task], file_path: Path = TASKS_FILE) -> None:
    # salveaza toate task urile intr un fisier json
    file_path.parent.mkdir(parents=True, exist_ok=True)
    data = []
    for task in tasks:
        data.append(task.model_dump(mode="json"))

    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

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
            for name in chapters:
                if not isinstance(name, str):
                    raise ValueError("numele capitolului trebuie sa fie text")
                add_item(task, name)

        tasks.append(task)
    return tasks
