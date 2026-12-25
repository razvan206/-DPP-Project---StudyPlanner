from datetime import date

from studyplanner.models import CheckListItem, Task
from studyplanner.validation import check_minutes, parse_text, validate_details

def is_duplicate(first: Task, second: Task) -> bool:
    return (first.title.strip().lower() == second.title.strip().lower()
        and first.subject.strip().lower() == second.subject.strip().lower()
        and first.task_type == second.task_type
        and first.deadline == second.deadline)

def add_task(tasks : list[Task], task : Task) -> None:
    if any(is_duplicate(task,t) for t in tasks):
        raise ValueError("Exista deja un task cu aceleasi informatii.")
    validate_details(task.task_type, task.details)
    tasks.append(task)

def find_task(tasks : list[Task], task_id : str) -> Task:
    for task in tasks:
        if task.id == task_id:
            return task 
    raise ValueError("Nu exista un task cu id-ul specificat.")
    
def remove_task(tasks : list[Task], task_id : str) -> Task: 
    return tasks.remove(find_task(tasks,task_id))

def set_done(tasks : list[Task], task_id : str, done : bool = True) -> None:
    task = find_task(tasks, task_id)
    task.status = "done" if done else "todo"

def add_item(task : Task, name : str, minutes : int = 0) -> None:
    check_minutes(minutes)
    task.checklist.append(CheckListItem(name=parse_text(name), minutes=minutes))

def find_item(task : Task, item_id : str) -> CheckListItem:
    for item in task.checklist:
        if item.id == item_id:
            return item
    raise ValueError("Nu exista un element cu id-ul specificat.")

def toggle_item(task : Task, item_id : str) -> None:
    item = find_item(task, item_id)
    item.done = not item.done
    item.done_date = date.today() if item.done else None

def delete_item(task : Task, item_id : str) -> None:
    task.checklist.remove(find_item(task, item_id))

def get_progress(task : Task) -> float:
    if not task.checklist:
        return 0.0
    return sum(item.done for item in task.checklist) / len(task.checklist)

def filter_by_status(tasks : list[Task], status : str) -> list[Task]:
    return [task for task in tasks if task.status == status]

def filter_by_type(tasks : list[Task], task_type : str) -> list[Task]:
    return [task for task in tasks if task.task_type == task_type]

def filter_by_subject(tasks : list[Task], subject : str) -> list[Task]:
    wanted = subject.strip().lower()
    return [task for task in tasks if task.subject.strip().lower() == wanted]

def sort_by_deadline(tasks: list[Task]) -> list[Task]:
    return sorted(tasks, key=lambda t: t.deadline)

def update_task(tasks: list[Task], task_id : str, changes : dict) -> None:
    t = find_task(tasks, task_id)
    update = Task.model_validate({**t.model_dump(),**changes, "id" : t.id})
    # i put "id" : t.id so we cannot overwrite the original task id 
    if any(is_duplicate(update,task) for task in tasks if task.id!=t.id):
        raise ValueError("Exista deja un task similar cu aceleasi informatii.")
    validate_details(update.task_type, update.details)
    tasks[tasks.index(t)] = update