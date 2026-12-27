import json
from datetime import date, timedelta
import streamlit as st
from app import format_time
from studyplanner import storage
from studyplanner.models import BLOCK_MINUTES
from studyplanner.planner import DAY_KEYS
from studyplanner.ui import day_names

intervals_file = storage.AVAILABILITY_FILE.with_name("availability_intervals.json")

def monday_of(day):
    return day - timedelta(days=day.weekday())

def change_week(offset):
    st.session_state["availability_monday"] += timedelta(weeks=offset)
    st.session_state.pop("undo_hours", None)

def valid_interval(interval):
    if not isinstance(interval, list) or len(interval) != 2:
        return False
    start, end = interval
    return type(start) is int and type(end) is int and 0 <= start < end <= storage.MINUTES_PER_DAY

def load_weeks(monday):
    weeks = {}
    if intervals_file.exists():
        weeks = json.loads(intervals_file.read_text(encoding="utf-8"))
        if not isinstance(weeks, dict):
            raise ValueError("program invalid")
        if weeks.keys() & DAY_KEYS:
            saved_date = date.fromtimestamp(intervals_file.stat().st_mtime)
            weeks = {monday_of(saved_date).isoformat(): weeks}

    week = weeks.setdefault(monday.isoformat(), {})
    if not isinstance(week, dict):
        raise ValueError("program invalid")
    for day in DAY_KEYS:
        intervals = week.setdefault(day, [])
        if not isinstance(intervals, list):
            raise ValueError("intervale invalide")
        previous_end = 0
        for interval in intervals:
            if not valid_interval(interval) or interval[0] < previous_end:
                raise ValueError("interval invalid sau suprapus")
            previous_end = interval[1]
    return weeks

def join_intervals(intervals):
    #unesc intervalele care se ating
    merged = []
    for start, end in intervals:
        if merged and merged[-1][1] == start:
            merged[-1][1] = end
        else:
            merged.append([start, end])
    return merged

def change_hours(intervals, selected, erase):
    start, end = selected
    #pastram minutele exacte, inclusiv in afara zonnei selectate
    parts = []
    for left, right in intervals:
        if left < start:
            parts.append([left, min(right, start)])
        if right > end:
            parts.append([max(left, end), right])
    if not erase:
        parts.append(selected)
    return join_intervals(sorted(parts))

def save_day(weeks, monday, day, updated, undo=False):
    week = weeks[monday.isoformat()]
    before = week[day]
    selected_date = monday + timedelta(days=DAY_KEYS.index(day))
    previous = None
    minutes_saved = False
    try:
        #planul foloseste doar urmatoarele 7 zile
        if 0 <= (selected_date - date.today()).days < 7:
            intervals = join_intervals(updated) if undo else updated
            blocks = sum((end - start) // BLOCK_MINUTES for start, end in intervals)
            previous = storage.load_availability()
            minutes = previous.copy() if previous else dict.fromkeys(DAY_KEYS, 0)
            minutes[day] = blocks * BLOCK_MINUTES
            storage.save_availability(minutes)
            minutes_saved = True
        week[day] = updated
        storage.save_json(weeks, intervals_file)
    except (OSError, ValueError):
        week[day] = before
        #daca nu s au salvat orelle, refacem disponibilitatea de dinainte
        if minutes_saved and previous is None:
            storage.AVAILABILITY_FILE.unlink(missing_ok=True)
        elif minutes_saved:
            storage.save_availability(previous)
        st.error("nu am putut salva programul, incearca din nou")
        return

    if minutes_saved:
        st.session_state.pop("study_plan", None)
    if undo:
        del st.session_state["undo_hours"]
    else:
        st.session_state["undo_hours"] = (day, before, updated)

def clock(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"

def interval_html(start, end):
    top = start * 100 / storage.MINUTES_PER_DAY
    height = (end - start) * 100 / storage.MINUTES_PER_DAY
    label = f"{clock(start)} – {clock(end)}"
    text = label if end - start >= BLOCK_MINUTES else ""
    return f'<div class="free" title="{label}" style="top:{top}%;height:{height}%">{text}</div>'

def week_html(schedule, monday):
    today = date.today()
    week_text = "saptamana asta" if monday == monday_of(today) else "in saptamana selectata"
    total = 0
    headings = '<div class="heading">ora</div>'
    hours = "".join(f"<div>{hour:02}:00</div>" for hour in range(24))
    columns = f'<div class="axis">{hours}</div>'

    for i, day in enumerate(DAY_KEYS):
        current = monday + timedelta(days=i)
        active = " today" if current == today else ""
        name = day_names[day][:3]
        headings += f'<div class="heading{active}">{name} <b>{current.day}</b></div>'
        columns += f'<div class="day{active}" data-day="{day}">'
        for start, end in schedule[day]:
            total += end - start
            columns += interval_html(start, end)
        columns += "</div>"

    return f"""
    <div class="week">
        <b class="summary">{format_time(total)} de studiu {week_text}</b>
        <div class="grid">{headings}{columns}</div>
    </div>
    """

#fiecare coloana reprezinta o zi, iar pozitia pe verticala reprezinta ora
calendar_css = """
.week {--hour:40px; font:14px var(--st-font, sans-serif); font-variant-numeric:tabular-nums}
.week .summary {display:block; margin-bottom:14px; color:#18593d; font-size:17px}
.week .grid {display:grid; grid-template-columns:58px repeat(7,minmax(0,1fr));
    background:white; border:1px solid #dfe7e1; border-radius:12px; overflow:hidden; user-select:none}
.week .heading {text-align:center; font-size:13px; padding:10px 0; color:#58736a}
.week .heading b {font-size:17px; color:#224839; display:inline-block; line-height:28px; width:28px}
.week .heading.today b {background:#20664e; border-radius:50%; color:white}
.week .axis {font-size:12px; color:#678078; text-align:center}
.week .axis div {height:var(--hour); line-height:24px}
.week .day {position:relative; border-left:1px solid #dde7e0; cursor:crosshair; touch-action:none}
.week .day.today {background:#f7fcf9}
.week .day::after {content:""; position:absolute; inset:0; pointer-events:none;
    background:linear-gradient(#245a421f 1px, transparent 1px 50%,
        #245a420a 50% calc(50% + 1px), transparent calc(50% + 1px));
    background-size:100% var(--hour)}
.week .free {position:absolute; left:0; right:0; overflow:hidden; cursor:ns-resize;
    background:#9ae6b9; box-shadow:inset 3px 0 #46b982; color:#145639;
    font-size:12px; line-height:20px; text-align:center; white-space:nowrap}
.week .brush {pointer-events:none; background:#5ed499ba; z-index:1}
.week .remove {background:#ffdcd6; color:#8d3122; box-shadow:inset 3px 0 #e08b7d}
@media(max-width:780px){
    .week .grid {grid-template-columns:44px repeat(7,minmax(0,1fr))}
    .week .heading b {display:block; margin:auto}
    .week .axis {font-size:10px}
    .week .free {font-size:0}
}
"""

#javascript urmareste miscarea mouse ului si trimite intervalul catre pythonn
calendar_js = """
export default function({parentElement, data, setTriggerValue}) {
    const root = parentElement.querySelector("#calendar")
    root.innerHTML = data.html
    const count = data.times.length - 1

    root.onpointerdown = event => {
        const column = event.target.closest(".day")
        if (!column || event.button !== 0 || !event.isPrimary) return

        const box = column.getBoundingClientRect()
        function slot(e) {
            const index = Math.floor((e.clientY - box.top) * count / box.height)
            return Math.max(0, Math.min(count - 1, index))
        }

        const first = slot(event)
        const erase = event.target.classList.contains("free")
        const preview = document.createElement("div")
        preview.className = erase ? "free brush remove" : "free brush"
        column.append(preview)
        column.setPointerCapture(event.pointerId)

        function selectHours(e) {
            const last = slot(e)
            const top = Math.min(first, last)
            const bottom = Math.max(first, last) + 1
            if (e.type === "pointerup") {
                const interval = [top * data.step, bottom * data.step]
                setTriggerValue("selection", {week: data.week, day: column.dataset.day, interval, erase})
                return
            }
            preview.style.top = top * 100 / count + "%"
            preview.style.bottom = (count - bottom) * 100 / count + "%"
            preview.textContent = data.times[top] + " – " + data.times[bottom]
        }
        selectHours(event)
        column.onpointermove = column.onpointerup = selectHours
        column.onlostpointercapture = () => {
            column.onpointermove = column.onpointerup = column.onlostpointercapture = null
            preview.remove()
        }
    }
}
"""

st.set_page_config(page_title="disponibilitate", layout="wide")
monday = st.session_state.setdefault("availability_monday", monday_of(date.today()))
sunday = monday + timedelta(days=6)
try:
    weeks = load_weeks(monday)
except (OSError, ValueError):
    st.error("nu am putut citi disponibilitatea salvata")
    st.stop()

schedule = weeks[monday.isoformat()]
selection = st.session_state.get("week_grid", {}).get("selection")
if isinstance(selection, dict) and selection.get("week") == monday.isoformat():
    day = selection.get("day")
    interval = selection.get("interval")
    erase = selection.get("erase")
    if day in DAY_KEYS and valid_interval(interval) and type(erase) is bool:
        updated = change_hours(schedule[day], interval, erase)
        save_day(weeks, monday, day, updated)
elif "undo_hours" in st.session_state:
    day, before, after = st.session_state["undo_hours"]
    if schedule[day] != after:
        del st.session_state["undo_hours"]
    elif st.session_state.get("undo_button"):
        save_day(weeks, monday, day, before, undo=True)

st.subheader("disponibilitate saptamanala")
html = week_html(schedule, monday)
dates = f"**{monday:%d.%m.%Y} – {sunday:%d.%m.%Y}**"
if not hasattr(st.components, "v2"):
    st.markdown(dates)
    st.html(f"<style>{calendar_css}</style>{html}")
    st.info("actualizeaza streamlit ca sa poti selecta orele in calendar")
    st.stop()

with st.container(horizontal=True, vertical_alignment="center", gap="xsmall"):
    st.button("←", help="saptamana trecuta", on_click=change_week, args=(-1,))
    st.markdown(dates, width="content")
    st.button("→", help="saptamana urmatoare", on_click=change_week, args=(1,))

calendar = st.components.v2.component("availability_grid", html='<div id="calendar"></div>',
                                      css=calendar_css, js=calendar_js)
times = [clock(t) for t in range(0, storage.MINUTES_PER_DAY + 1, BLOCK_MINUTES)]
data = {"html": html, "week": monday.isoformat(), "step": BLOCK_MINUTES, "times": times}
calendar(key="week_grid", data=data)

if "undo_hours" in st.session_state:
    st.button("anuleaza ultima modificare", key="undo_button")
