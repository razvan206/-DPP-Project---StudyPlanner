from datetime import date, timedelta
import streamlit as st
from studyplanner import storage
from studyplanner.settings import DEFAULT_AVAILABILITY
from studyplanner.tasks import find_task, find_item, toggle_item
from studyplanner.ui import checklist_minutes

def reload_tasks():
    try:
        st.session_state["tasks"] = storage.load_tasks()
    except (OSError, ValueError):
        st.error("nu am putut incarca task-urile din data/tasks.json")
        st.stop()

def init_state():
    #citim fisierul o singura data la inceputul sesiunii
    if "tasks" not in st.session_state:
        reload_tasks()
    if "selected_task_id" not in st.session_state:
        st.session_state["selected_task_id"] = None

def get_tasks():
    init_state()
    return st.session_state["tasks"]

def get_availability():
    #programul poate fi modificat si din consolaa
    try:
        availability = storage.load_availability()
    except OSError:
        st.error("nu am putut citi disponibilitatea salvata")
        st.stop()
    except ValueError:
        st.warning("programul salvat este invalid, se folosesc valorile implicite")
        availability = None
    if availability is None:
        return DEFAULT_AVAILABILITY.copy()
    return availability

def save_changes():
    tasks = get_tasks()
    try:
        storage.save_tasks(tasks)
        return True
    except OSError:
        st.error("nu am putut salva modificarile in data/tasks.json")
        return False

def select_task(task_id):
    #pastram id ul pentru ca ordinea task urilor se poate schhimba
    st.session_state["selected_task_id"] = task_id

def clear_selection():
    st.session_state["selected_task_id"] = None

def get_selected_task():
    tasks = get_tasks()
    task_id = st.session_state["selected_task_id"]
    if task_id is None:
        return None
    try:
        return find_task(tasks, task_id)
    except ValueError:
        #task ul selectat a fost sters
        clear_selection()
        return None

def toggle_checklist_item(task_id, item_id):
    tasks = get_tasks()
    try:
        task = find_task(tasks, task_id)
        item = find_item(task, item_id)
    except ValueError:
        st.error("nu am gasit task-ul sau elementul din lista")
        return False

    old_done = item.done
    old_date = item.done_date
    old_minutes = task.remaining_minutes

    #toggle item modifica atat bifa cat si data bifarii
    toggle_item(task, item_id)
    total, remaining = checklist_minutes(task)
    if total > 0:
        task.remaining_minutes = remaining

    if save_changes():
        return True

    #daca salvarea esueaza, revenim la val anterioare
    item.done = old_done
    item.done_date = old_date
    task.remaining_minutes = old_minutes
    return False

def get_weekly_activity(today=None):
    if today is None:
        today = date.today()
    #weeekday() este 0 luni, 1 marti si tot asa
    monday = today - timedelta(days=today.weekday())
    activity = []
    for task in get_tasks():
        for item in task.checklist:
            if not item.done or item.done_date is None:
                continue
            if monday <= item.done_date <= today:
                row = {
                    "data": item.done_date,
                    "materie": task.subject,
                    "task": task.title,
                    "element bifat": item.name
                }
                activity.append(row)
    return activity
