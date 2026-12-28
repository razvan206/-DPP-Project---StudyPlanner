from datetime import date, timedelta
import streamlit as st
from studyplanner import storage
from studyplanner.settings import DEFAULT_AVAILABILITY

def reload_tasks():
    try:
        st.session_state["tasks"] = storage.load_tasks()
    except (OSError, ValueError):
        st.error("nu am putut incarca task-urile din data/tasks.json")
        st.stop()

def get_tasks():
    #citim fisierul o singura data la inceputul sesiunii
    if "tasks" not in st.session_state:
        reload_tasks()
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

def monday_of(day):
    #weeekday() este 0 luni, 1 marti si tot asa
    return day - timedelta(days=day.weekday())

def get_weekly_activity(today=None):
    if today is None:
        today = date.today()
    monday = monday_of(today)
    activity = []
    for task in get_tasks():
        for item in task.checklist:
            if item.done and item.done_date and monday <= item.done_date <= today:
                row = {
                    "data": item.done_date,
                    "materie": task.subject,
                    "task": task.title,
                    "element bifat": item.name
                }
                activity.append(row)
    return activity
