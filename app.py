from datetime import date
import streamlit as st
from studyplanner import web_state
from studyplanner.planner import day_key
from studyplanner.tasks import filter_by_status, sort_by_deadline
from studyplanner.ui import checklist_minutes, checklist_progress, day_names

def format_time(minutes):
    hours = minutes // 60
    rest = minutes % 60
    if hours == 0:
        return f"{minutes} min"
    if rest == 0:
        return f"{hours} h"
    return f"{hours} h {rest} min"

def show_statistics(tasks, pending):
    minutes = 0
    for task in pending:
        total, remaining = checklist_minutes(task)
        if total > 0:
            minutes += remaining
        else:
            minutes += task.remaining_minutes

    finished = len(tasks) - len(pending)
    columns = st.columns(4)
    columns[0].metric("total task-uri", len(tasks))
    columns[1].metric("terminate", finished)
    columns[2].metric("de facut", len(pending))
    columns[3].metric("timp ramas", format_time(minutes))

def show_deadlines(pending, today):
    st.subheader("termene limita")
    overdue = []
    upcoming = []
    for task in sort_by_deadline(pending):
        days = (task.deadline - today).days
        row = {
            "termen": task.deadline,
            "task": task.title,
            "materie": task.subject
        }
        if days < 0:
            overdue.append(row)
        elif days < 7:
            #includem ziuua de azi si urmatoarele 6 zile
            upcoming.append(row)

    dates = {"termen": st.column_config.DateColumn(format="DD.MM.YYYY")}
    if overdue:
        st.markdown("**termene depasite**")
        st.dataframe(overdue, hide_index=True, column_config=dates, alt="task-uri cu termen depasit")

    st.markdown("**urmatoarele 7 zile**")
    if upcoming:
        st.dataframe(upcoming, hide_index=True, column_config=dates, alt="task-uri de terminat in urmatoarele 7 zile")
    else:
        st.caption("nu ai termene in urmatoarele 7 zile")

def task_progress(task):
    if task.is_done:
        return 1
    #daca lipsesc estimarri, folosim numarul de bife
    return checklist_progress(task)

def show_subject_progress(tasks):
    st.subheader("progres pe materii")
    subjects = {}
    for task in tasks:
        subject = task.subject.strip().lower()
        if subject not in subjects:
            subjects[subject] = []
        subjects[subject].append(task)

    #facemm media progresului tas urilor de la fiecare materie
    for subject in sorted(subjects):
        total = 0
        for task in subjects[subject]:
            total += task_progress(task)
        average = total / len(subjects[subject])
        percent = round(average * 100)
        st.progress(percent, text=f"{subject} · {percent}%")

def show_weekly_activity(today):
    st.subheader("ce ai bifat saptamana asta")
    activity = web_state.get_weekly_activity(today)
    if not activity:
        st.caption("nu ai bifat inca niciun element saptamana asta")
        return
    st.dataframe(
        activity,
        hide_index=True,
        column_config={"data": st.column_config.DateColumn(format="DD.MM.YYYY")},
        alt="elemente bifate de luni pana azi, pe task-uri si materii"
    )

def main():
    st.set_page_config(page_title="studyplanner", layout="wide")
    today = date.today()
    day = day_key(today)
    availability = web_state.get_availability()

    header, actions = st.columns([3, 1], vertical_alignment="center")
    header.title("studyplanner")
    header.caption(f"{day_names[day]}, {today.strftime('%d.%m.%Y')} · timp disponibil azi: {format_time(availability[day])}")
    if actions.button("reincarca datele", icon=":material/refresh:"):
        web_state.reload_tasks()

    tasks = web_state.get_tasks()
    pending = filter_by_status(tasks, "todo")
    with st.container(border=True):
        show_statistics(tasks, pending)

    if not tasks:
        st.info("adauga primul task din consola, apoi apasa pe «reincarca datele»")
        return

    left, right = st.columns([3, 2], gap="large")
    with left:
        show_deadlines(pending, today)
    with right:
        show_subject_progress(tasks)
    st.divider()
    show_weekly_activity(today)

if __name__ == "__main__":
    page = st.navigation([
        st.Page(main, title="Dashboard", icon=":material/dashboard:", default=True),
        st.Page("pages/1_Tasks.py", title="Task-uri", icon=":material/checklist:"),
        st.Page("pages/2_Add_Edit.py", title="Adauga task", icon=":material/edit:"),
        st.Page("pages/5_Availability.py", title="Disponibilitate", icon=":material/schedule:"),
        st.Page("pages/3_Study_Plan.py", title="Plan de studiu", icon=":material/calendar_month:"),
        st.Page("pages/4_Settings.py", title="Setari", icon=":material/settings:"),
    ])
    page.run()
