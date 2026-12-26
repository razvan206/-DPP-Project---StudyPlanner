from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from studyplanner.planner import generate_plan
from studyplanner.storage import load_settings, load_tasks
from studyplanner.web_state import get_availability


def plan_as_text(plan: dict) -> str:
    lines = ["Plan de studiu"]

    for day in plan["days"]:
        lines.append(f"\n{day['date']} - timp liber: {day['free_minutes']} min")
        if not day["blocks"]:
            lines.append("  Nu sunt sesiuni planificate.")
        for block in day["blocks"]:
            lines.append(
                f"  {block['minutes']} min - {block['title']} ({block['subject']})"
            )

    if plan["unallocated"]:
        lines.append("\nTask-uri nealocate:")
        for task in plan["unallocated"]:
            lines.append(
                f"  {task['title']}: {task['minutes_left']} min "
                f"(termen: {task['deadline']})"
            )
    else:
        lines.append("\nNu sunt task-uri nealocate.")

    return "\n".join(lines)


def chart_data_for_plan(plan: dict) -> pd.DataFrame:
    subjects = sorted(
        {
            block["subject"]
            for day in plan["days"]
            for block in day["blocks"]
        }
    )
    rows = []

    #adunam minutele fiecarei materii pentru fiecare zi
    for day in plan["days"]:
        minutes_by_subject = {}
        for block in day["blocks"]:
            subject = block["subject"]
            minutes_by_subject[subject] = (
                minutes_by_subject.get(subject, 0) + block["minutes"]
            )

        for subject in subjects:
            rows.append(
                {
                    "Zi": pd.Timestamp(day["date"]),
                    "Materie": subject,
                    "Minute": minutes_by_subject.get(subject, 0),
                }
            )

    #zilele raman in ordinea din calendar
    return pd.DataFrame(rows, columns=["Zi", "Materie", "Minute"]).sort_values(
        ["Zi", "Materie"],
        kind="stable",
    )


def sessions_for_day(day: dict) -> list[dict]:
    sessions = {}
    #adunam blocurile de 30 de minute pentru acelasi task
    for block in day["blocks"]:
        session = sessions.setdefault(
            block["task_id"],
            {
                "task_id": block["task_id"],
                "title": block["title"],
                "subject": block["subject"],
                "minutes": 0,
            },
        )
        session["minutes"] += block["minutes"]
    return list(sessions.values())


def session_widget_key(day: date, session: dict) -> str:
    return (
        f"study_session_{day.isoformat()}_"
        f"{session['task_id']}_{session['minutes']}"
    )


WEEKDAY_NAMES = ("Luni", "Marti", "Miercuri", "Joi", "Vineri", "Sambata", "Duminica")

st.set_page_config(page_title="Plan de studiu", layout="wide")
st.title("Planul saptamanii")
st.caption("Organizeaza timpul de lucru si vezi dintr-o privire ce mai ai de facut.")

try:
    tasks = load_tasks()
except (OSError, ValueError) as error:
    st.error(f"Nu am putut incarca task-urile: {error}")
    st.stop()

try:
    #planul foloseste ponderile si multiplicatorii salvati in setari
    priority_settings = load_settings()
except (OSError, ValueError) as error:
    st.error(f"Nu am putut incarca setarile prioritatii: {error}")
    st.stop()

availability = get_availability()
generate_clicked = st.button("Genereaza planul saptamanal", type="primary")
if generate_clicked:
    st.session_state["study_plan"] = generate_plan(
        tasks,
        availability,
        priority_settings,
        date.today(),
        days=7,
    )

plan = st.session_state.get("study_plan")
if plan is None:
    with st.container(border=True):
        st.subheader("Inca nu ai generat un plan")
        st.write("Apasa butonul de mai sus pentru a-ti organiza urmatoarele 7 zile.")
        if not tasks:
            st.caption("Nu ai task-uri salvate momentan. Poti adauga unele din consola.")
    st.caption("Disponibilitatea salvata din pagina Setari este folosita pentru calcul.")
else:
    active_tasks = [
        task
        for task in tasks
        if task.status == "todo" and task.remaining_minutes > 0
    ]
    sessions_by_day = [
        (day, sessions_for_day(day))
        for day in plan["days"]
    ]
    allocated_minutes = sum(
        block["minutes"]
        for day in plan["days"]
        for block in day["blocks"]
    )
    session_count = sum(len(sessions) for _, sessions in sessions_by_day)
    unallocated_minutes = sum(task["minutes_left"] for task in plan["unallocated"])

    st.caption(
        f"Plan pentru {plan['days'][0]['date'].strftime('%d.%m.%Y')} - "
        f"{plan['days'][-1]['date'].strftime('%d.%m.%Y')}"
    )

    metric_columns = st.columns(4)
    metric_values = [
        ("Task-uri active", len(active_tasks)),
        ("Sesiuni", session_count),
        ("Timp planificat", f"{allocated_minutes / 60:.1f} h"),
        ("Timp nealocat", f"{unallocated_minutes} min"),
    ]
    for column, (label, value) in zip(metric_columns, metric_values):
        with column:
            with st.container(border=True):
                st.metric(label, value)

    st.divider()
    chart_data = chart_data_for_plan(plan)
    if not chart_data.empty:
        with st.container(border=True):
            st.subheader("Cum se imparte timpul")
            st.caption(
                "Zilele sunt in ordine cronologica. Barele separate arata timpul "
                "pentru fiecare materie."
            )
            chart_data["Eticheta"] = chart_data["Zi"].apply(
                lambda day: (
                    f"{WEEKDAY_NAMES[day.weekday()]} {day.strftime('%d.%m')}"
                )
            )
            day_order = chart_data["Eticheta"].drop_duplicates().tolist()
            chart = (
                alt.Chart(chart_data)
                .mark_bar()
                .encode(
                    x=alt.X(
                        "Eticheta:N",
                        sort=day_order,
                        title=None,
                        axis=alt.Axis(labelAngle=-35),
                    ),
                    xOffset=alt.XOffset("Materie:N"),
                    y=alt.Y("Minute:Q", stack=None, title="Minute"),
                    color=alt.Color("Materie:N", title="Materie"),
                    tooltip=["Eticheta:N", "Materie:N", "Minute:Q"],
                )
                .properties(height=360)
            )
            st.altair_chart(chart, use_container_width=True)
    else:
        st.info("Nu exista sesiuni de lucru planificate pentru perioada aceasta.")

    st.subheader("Programul pe zile")
    st.caption(
        "Sesiunile sunt afisate in ordinea recomandata. Ore exacte nu sunt "
        "calculate, deoarece disponibilitatea este introdusa in minute pe zi."
    )
    for day, day_sessions in sessions_by_day:
        weekday = WEEKDAY_NAMES[day["date"].weekday()]
        used_minutes = day["capacity"] - day["free_minutes"]
        planned_day_minutes = sum(
            session["minutes"]
            for session in day_sessions
        )
        completed_day_minutes = sum(
            session["minutes"]
            for session in day_sessions
            if st.session_state.get(
                session_widget_key(day["date"], session),
                False,
            )
        )
        with st.container(border=True):
            day_info, sessions = st.columns([1, 3])
            with day_info:
                st.markdown(f"#### {weekday}")
                st.caption(day["date"].strftime("%d.%m.%Y"))
                if day["capacity"] > 0:
                    st.markdown("**Timp ocupat din timpul disponibil**")
                    st.progress(
                        used_minutes / day["capacity"],
                    )
                    st.caption(
                        f"ocupat {used_minutes} min | "
                        f"libere {day['free_minutes']} min"
                    )
                else:
                    st.caption("Fara timp disponibil")
                if planned_day_minutes:
                    st.markdown("**Sesiuni terminate**")
                    st.progress(
                        completed_day_minutes / planned_day_minutes,
                    )
                    st.caption(
                        f"studiat {completed_day_minutes} / "
                        f"{planned_day_minutes} min"
                    )
                else:
                    st.caption("Nicio sesiune planificata")
            with sessions:
                if not day["blocks"]:
                    st.write("Nu sunt sesiuni planificate.")
                else:
                    for session_number, session in enumerate(day_sessions, start=1):
                        session_info, session_time = st.columns([4, 1])
                        with session_info:
                            st.markdown(
                                f"**Sesiunea {session_number}: {session['subject']}**"
                            )
                            st.caption(session["title"])
                            st.checkbox(
                                "Am terminat sesiunea",
                                key=session_widget_key(day["date"], session),
                            )
                        with session_time:
                            st.metric("Durata", f"{session['minutes']} min")

    if plan["unallocated"]:
        st.divider()
        st.subheader("Task-uri care nu incap")
        st.warning(
            f"{len(plan['unallocated'])} task-uri au timp ramas dupa planificare."
        )
        for task in plan["unallocated"]:
            with st.container(border=True):
                task_info, time_info = st.columns([3, 1])
                with task_info:
                    st.markdown(f"**{task['title']}**")
                    st.caption(f"Deadline: {task['deadline'].strftime('%d.%m.%Y')}")
                with time_info:
                    st.metric("Minute ramase", task["minutes_left"])
    elif not active_tasks:
        st.info("Nu exista task-uri active de planificat.")
    else:
        st.success("Toate task-urile active au fost planificate.")

    st.divider()
    st.download_button(
        "Descarca planul .txt",
        data=plan_as_text(plan),
        file_name=f"plan_{date.today().isoformat()}.txt",
        mime="text/plain",
    )