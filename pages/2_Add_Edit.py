import streamlit as st 
from studyplanner.validation import parse_text, DETAIL_DATE_FIELDS
from studyplanner.storage import load_tasks, save_tasks
from studyplanner.priority import final_score, level
from studyplanner.models import CheckListItem, Task, TASK_TYPES, MIN_DIFFICULTY, MAX_DIFFICULTY, MIN_POINTS, MAX_POINTS, MIN_REMAINING_MINUTES, BLOCK_MINUTES, TYPE_FIELDS, CHECKLIST_LABELS, PRIORITY_LEVELS
from studyplanner.tasks import sort_by_deadline, get_progress, add_task, remove_task, set_done, filter_by_status, filter_by_subject, filter_by_type, add_task, add_item, find_task, update_task
from datetime import date

FIELD_LABELS = {
    "number": "Numarul temei",
    "link": "Link",
    "submission_platform": "Platforma de incarcare",
    "soft_deadline": "Deadline recomandat",
    "hard_deadline": "Deadline final",
    "penalty_hard_deadline_per_day": "Penalizare pe zi de intarziere",
    "classmates": "Colegi de echipa",
    "steps": "Etape",
    "presentation_date": "Data prezentarii",
    "room": "Sala",
    "start_hour": "Ora de inceput",
    "format": "Formatul examenului",
    "allowed_materials": "Materiale permise",
    "min_grade_to_pass": "Nota minima de trecere",
}
tasks = load_tasks()
edit_id = st.session_state.get("edit_id")
try:
    old = find_task(tasks, edit_id) if edit_id else None
except ValueError:
    old = None
st.title("Adauga/Editeaza un task :")
details = {}

PINNED_LEVELS = {"Automata" : None, "Mare" : "high", "Medie" : "medium", "Mica" : "low" }
names = list(PINNED_LEVELS)
levels = list(PINNED_LEVELS.values())
TYPES = {"Tema" : "homework", "Proiect": "project", "Examen" : "exam"}

title = st.text_input("Titlu",value=old.title if old else "")
subject = st.text_input("Materie",value=old.subject if old else "")
type_choice = st.selectbox("Tip", TYPES.keys() ,index=TASK_TYPES.index(old.task_type) if old else 0)
task_type = TYPES[type_choice]
deadline = st.date_input("Deadline",format ="DD.MM.YYYY",value=old.deadline if old else date.today())
points = st.number_input("Puncte", min_value = float(MIN_POINTS), max_value = float(MAX_POINTS), step=0.5,value=old.points if old else float(MIN_POINTS))
remaining_minutes = st.number_input("Minute ramase", min_value=MIN_REMAINING_MINUTES, step=BLOCK_MINUTES,value=old.remaining_minutes if old else MIN_REMAINING_MINUTES)
old_details = old.details if old else {}
for name, field_type in TYPE_FIELDS[task_type].items():
    if name in DETAIL_DATE_FIELDS:
        value = st.date_input(FIELD_LABELS[name], format="DD.MM.YYYY",value = old_details.get(name) or None)
        details[name] = value.isoformat() if value else ""
    elif field_type is int:
        details[name] = st.number_input(FIELD_LABELS[name],min_value=0, step=1,value=old_details.get(name,0))
    elif field_type is float:
        details[name] = st.number_input(FIELD_LABELS[name],min_value=0.0, step=0.5,value=float(old_details.get(name,0.0)))
    elif field_type is list:
        text = st.text_area(FIELD_LABELS[name], help="Cate un element pe rand",value="\n".join(old_details.get(name, [])))
        details[name] = [line.strip() for line in text.splitlines() if line.strip()]
    else:
        details[name] = st.text_input(FIELD_LABELS[name],value=old_details.get(name, ""))
difficulty = st.slider("Dificultate", MIN_DIFFICULTY, MAX_DIFFICULTY,value=old.difficulty if old else MIN_DIFFICULTY)
choice = st.selectbox("Prioritate manuala", names, index = levels.index(old.pinned_level) if old else 0)
priority = PINNED_LEVELS[choice]
checklist_text = st.text_area(CHECKLIST_LABELS[task_type], help="Cate un element pe rand",value="\n".join(item.name for item in old.checklist) if old else "")

text_add="Salveaza"
icon_add=":material/save:"

text_edit="Editeaza"
icon_edit=":material/edit:"

if old :
    text, icon = text_edit, icon_edit
else:
    text, icon = text_add, icon_add
if st.button(text, icon=icon):
    try:
        task_nou = Task(title = parse_text(title), subject = parse_text(subject), task_type = task_type, deadline = deadline, points = points, remaining_minutes = remaining_minutes, difficulty = difficulty, details=details, pinned_level = priority)
        old_items = {item.name : item for item in old.checklist} if old else {}
        for line in checklist_text.splitlines():
            item_name = line.strip()
            if item_name in old_items:
                task_nou.checklist.append(old_items[item_name])
            elif item_name:
                add_item(task_nou, item_name)
        if not old :
            add_task(tasks, task_nou)
        else:
            update_task(tasks,edit_id,task_nou.model_dump(exclude = {"status", "manual_boost"}))
        save_tasks(tasks)
        st.session_state["tasks"] = tasks
        st.session_state.pop("edit_id",None)
        st.switch_page("pages/1_Tasks.py")
    except ValueError as error:
        st.error(str(error))