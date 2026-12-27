import streamlit as st 
from studyplanner.storage import load_tasks, save_tasks, load_settings
from studyplanner.priority import final_score, level, sort_by_priority
from studyplanner.models import CheckListItem, Task, TASK_TYPES
from studyplanner.tasks import sort_by_deadline, get_progress, add_task, remove_task, set_done, filter_by_status, filter_by_subject, filter_by_type, toggle_item
from datetime import date
from studyplanner.ui import toggle_task_item
from studyplanner.web_state import get_availability

LEVEL_COLORS = {"Critica": "red", "Mare": "orange", "Medie": "blue", "Mica": "gray"}
TYPES = {"Tema": "homework", "Proiect": "project", "Examen": "exam"}
REVERSED_TYPES = {"homework" : "Tema", "project" : "Proiect", "exam" : "Examen"}
if "snow_shown" not in st.session_state:
    st.session_state["snow_shown"] = True
    st.snow()

@st.dialog("Stergi task-ul?")
def confirm_delete(task):
    st.write(f"{task.title} va fi sters definitiv.")
    if st.button("Da, sterge"):
        remove_task(tasks, task.id)
        save_tasks(tasks)
        st.session_state["tasks"] = tasks
        st.rerun() 

tasks = load_tasks()
availability = get_availability()
settings = load_settings()

col1, col2 = st.columns([2,1], vertical_alignment = "bottom")
with col1:
    st.title("Tasks")

with col2:
    if st.button("Adauga", icon = ":material/add:", width="stretch"):
        st.session_state.pop("edit_id", None)
        st.switch_page("pages/2_Add_Edit.py")

if not tasks:
    st.info("Nu ai task-uri adaugate!")

status1 = st.sidebar.selectbox("Filtru dupa status", ["Toate","De facut","Terminate"])

visible1 = tasks

if status1 == "De facut":
    visible1 = filter_by_status(visible1,"todo")
elif status1 == "Terminate":
    visible1 = filter_by_status(visible1,"done")

visible2 = visible1
subjects=sorted({task.subject for task in visible1})
status2 = st.sidebar.selectbox("Filtru dupa materie", ["Toate"] + subjects)
if status2 != "Toate":
    visible2 = filter_by_subject(visible2, status2)

visible3 = visible2
status3 = st.sidebar.selectbox("Filtru dupa tip", ["Toate"] + list(TYPES.keys()))

if status3 != "Toate":
    visible3 = filter_by_type(visible3,TYPES[status3])

st.html('<style>[data-testid="stDialog"] { align-items: center; }</style>')

order = st.sidebar.selectbox("Sorteaza dupa", ["Deadline", "Prioritate"])
if order == "Prioritate":
    sorted_tasks = sort_by_priority(visible3, date.today(), availability, settings)
else:
    sorted_tasks = sort_by_deadline(visible3)

for task in sorted_tasks:
    with st.container(border=True):
        if task.is_done:
            st.subheader(f":green[:material/check_circle:] ~~{task.title}~~")
        else:
            st.subheader(task.title)
        st.caption(f"{task.subject} - {REVERSED_TYPES[task.task_type]}")

        if not task.is_done:
            score = final_score(task, date.today(), availability, settings)
            priority = level(score)
            st.badge(f"Prioritate {level(score).lower()} ({score:.0f})", color=LEVEL_COLORS[priority])

        if task.checklist:
            progress = get_progress(task)
            st.progress(progress, text=f"{progress:.0%}")

            with st.expander("Checklist"):
                for item in task.checklist:
                    checked = st.checkbox(item.name, value = item.done, key = f"item_{item.id}")
                    if checked != item.done : 
                        toggle_task_item(tasks,task,item)
                        save_tasks(tasks)
                        st.session_state["tasks"] = tasks
                        st.rerun()

        col1, col2, col3, col4 = st.columns([4,1,1,2])
        col1.metric("Deadline",task.deadline.strftime("%d.%m.%Y"))
        col2.metric("Puncte", task.points)
        col3.metric("Dificultate", f"{task.difficulty}/5")
        col4.metric("Minute ramase", task.remaining_minutes)

        if task.is_done:
            label, icon = ":green[Redeschide]", ":material/undo:"
        else:
            label, icon = ":green[Termina]", ":material/check_circle:"

        col5,col6,col7 = st.columns(3)
        with col5:
            if st.button(label, icon=icon, key=f"done_{task.id}", width="stretch"):
                set_done(tasks, task.id, not task.is_done)
                save_tasks(tasks)
                st.session_state["tasks"] = tasks
                st.toast(":blue[Task actualizat.]")
                st.rerun()
        with col6:
            if st.button(":red[Sterge]",icon= ":material/delete:",key=f"remove_{task.id}",width="stretch"):
                confirm_delete(task)
        with col7:
            if st.button("Editeaza", icon=":material/edit:", key=f"edit_{task.id}", width="stretch"):
                st.session_state["edit_id"] = task.id
                st.switch_page("pages/2_Add_Edit.py")
