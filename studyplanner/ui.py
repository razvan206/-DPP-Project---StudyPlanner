from datetime import date

from studyplanner import storage
from studyplanner.models import Task, CHECKLIST_LABELS, TASK_TYPES, BLOCK_MINUTES
from studyplanner.tasks import add_task, update_task, remove_task, set_done
from studyplanner.tasks import add_item, toggle_item, delete_item, get_progress
from studyplanner.validation import parse_text, parse_date, parse_points
from studyplanner.validation import parse_difficulty, parse_minutes
from studyplanner.planner import day_key, generate_plan
from studyplanner.settings import DEFAULT_AVAILABILITY

type_names = {"homework": "tema", "project": "proiect", "exam": "examen"}
day_names = {
    "mon": "luni", "tue": "marti", "wed": "miercuri", "thu": "joi",
    "fri": "vineri", "sat": "sambata", "sun": "duminica"
}
#pentru fiecare camp avem mesajul si functia care verifica raspunsul
fields = {
    "title": ("titlu", parse_text),
    "subject": ("materie", parse_text),
    "deadline": ("termen (aaaa-ll-zz)", parse_date),
    "points": ("puncte (0-10)", parse_points),
    "difficulty": ("dificultate (1-5)", parse_difficulty),
    "remaining_minutes": ("minute ramase", parse_minutes),
    "name": ("nume", parse_text),
    "minutes": ("minute estimate (0 daca nu stii)", parse_minutes)
}

def show_menu():
    print("\n===== studyplanner =====")
    print("1. afiseaza task-urile")
    print("2. adauga un task")
    print("3. modifica un task")
    print("4. sterge un task")
    print("5. marcheaza un task ca terminat sau redeschide-l")
    print("6. bifeaza cerinte, functionalitati sau capitole")
    print("7. afiseaza detaliile unui task")
    print("8. genereaza planul saptamanal")
    print("9. modifica disponibilitatea saptamanala")
    print("0. iesire")
    return read_number("alege o optiune: ", 9)

def read_number(message, maximum):
    while True:
        answer = input(message)
        try:
            number = int(answer)
            if 0 <= number <= maximum:
                return number
            print(f"alege un numar intre 0 si {maximum}")
        except ValueError:
            print("introdu un numar intreg")

def show_error(error):
    message = str(error).lower()
    print(message.rstrip("."))

def read_field(field, current=None):
    message, parse = fields[field]
    if current is not None:
        message += f" [{current}]"
    while True:
        value = input(message + ": ").strip()
        #la modificare, enter pastreaza valoarwa veche
        if value == "" and current is not None:
            return current
        try:
            return parse(value)
        except ValueError as error:
            show_error(error)

def confirm(message):
    while True:
        answer = input(message + " (da/nu): ").strip().lower()
        if answer == "da":
            return True
        if answer == "nu":
            return False
        print("raspunde cu da sau nu")

#daca lipsste o estimare, timpul ramas se introduce manual
def checklist_minutes(task):
    total = 0
    remaining = 0
    for item in task.checklist:
        if item.minutes == 0:
            return 0, 0
        total += item.minutes
        if not item.done:
            remaining += item.minutes
    return total, remaining

def remaining_minutes(task, ask=False):
    total, remaining = checklist_minutes(task)
    if total > 0:
        return remaining
    if ask:
        return read_field("remaining_minutes", task.remaining_minutes)
    return task.remaining_minutes

def format_time(minutes):
    hours = minutes // 60
    rest = minutes % 60
    if hours == 0:
        return f"{minutes} min"
    if rest == 0:
        return f"{hours} h"
    return f"{hours} h {rest} min"

def checklist_progress(task):
    total, remaining = checklist_minutes(task)
    if total > 0:
        return (total - remaining) / total
    #daca lipsesc estimari, numar bifele
    return get_progress(task)

def progress_text(task):
    return f"{round(checklist_progress(task) * 100)}%"

def status_text(task):
    if task.is_done:
        return "terminat"
    return "de facut"

def show_tasks(tasks):
    if not tasks:
        print("nu ai niciun task")
        return
    for number, task in enumerate(tasks, start=1):
        status = status_text(task)
        line = f"{number}. {task.title} | {task.subject} | {task.deadline} | {status}"
        if task.checklist:
            line += " | " + progress_text(task)
        print(line)

def read_availability(current):
    print("\ncate minute poti studia in fiecare zi?")
    print(f"planul foloseste sesiuni de {BLOCK_MINUTES} de minute")
    print("0 pentru o zi libera, enter pastreaza valoarea afisata, q anuleaza")
    availability = current.copy()
    for day, name in day_names.items():
        while True:
            answer = input(f"{name} [{current[day]}]: ").strip()
            if answer == "":
                break
            if answer.lower() == "q":
                return None
            try:
                minutes = parse_minutes(answer)
                if minutes <= storage.MINUTES_PER_DAY:
                    availability[day] = minutes
                    break
                print(f"o zi are cel mult {storage.MINUTES_PER_DAY} de minute")
            except ValueError as error:
                show_error(error)
    return availability

def get_availability(edit=False):
    try:
        current = storage.load_availability()
    except OSError as error:
        show_error(error)
        return None
    except ValueError:
        print("disponibilitatea salvata nu este valida")
        if not confirm("vrei sa introduci din nou disponibilitatea?"):
            return None
        current = None

    if current is not None and not edit:
        return current
    if current is None:
        current = DEFAULT_AVAILABILITY

    availability = read_availability(current)
    if availability is None:
        return None
    try:
        storage.save_availability(availability)
        print("disponibilitatea a fost salvata")
    except OSError as error:
        print("disponibilitatea nu a fost salvata")
        show_error(error)
    return availability

def show_study_plan(tasks):
    availability = get_availability()
    if availability is None:
        return
    try:
        settings = storage.load_settings()
    except (OSError, ValueError) as error:
        print("nu am putut incarca setarile prioritatii")
        show_error(error)
        return
    plan = generate_plan(tasks, availability, settings, date.today())

    print("\nplanul pentru urmatoarele 7 zile")
    for day in plan["days"]:
        key = day_key(day["date"])
        minutes = availability[key]
        print(f"\n{day_names[key]} {day['date']} | disponibil: {minutes} min")
        if minutes != day["capacity"]:
            print(f"timp pentru sesiuni complete: {day['capacity']} min")
        if not day["blocks"]:
            print("  nu sunt sesiuni planificate")
        for block in day["blocks"]:
            print(f"  {block['minutes']} min - {block['title']} ({block['subject']})")
        used = day["capacity"] - day["free_minutes"]
        print(f"timp liber: {minutes - used} min")

    if plan["unallocated"]:
        print("\ntask-uri care nu incap in plan:")
        for task in plan["unallocated"]:
            print(
                f"  {task['title']}: {task['minutes_left']} min "
                f"(termen: {task['deadline']})"
            )
    else:
        print("\nnu sunt task-uri nealocate")

def choose_from_list(items, message):
    number = read_number(message, len(items))
    if number == 0:
        return None
    #in meniu numaram de la 1,iar in lista de la 0
    return items[number - 1]

def choose_task(tasks):
    show_tasks(tasks)
    if not tasks:
        return None
    return choose_from_list(tasks, "numarul task-ului (0 pentru inapoi): ")

def show_checklist(task):
    print(CHECKLIST_LABELS[task.task_type].lower())
    if not task.checklist:
        print("lista este goala")
        return
    done = 0
    for number, item in enumerate(task.checklist, start=1):
        if item.done:
            mark = "[x]"
            done += 1
        else:
            mark = "[ ]"
        line = f"{number}. {mark} {item.name}"
        if item.minutes > 0:
            line += f" ({item.minutes} min)"
        print(line)
    print("progres:", progress_text(task), f"({done}/{len(task.checklist)})")

def show_task_details(task):
    print("titlu:", task.title)
    print("materie:", task.subject)
    print("tip:", type_names[task.task_type])
    print("termen:", task.deadline)
    print("puncte:", task.points)
    print("dificultate:", task.difficulty)
    print("minute ramase:", remaining_minutes(task))
    print("status:", status_text(task))
    for key, value in task.details.items():
        label = key.replace("_", " ")
        print(label + ":", value)
    show_checklist(task)

def read_items(task):
    print(CHECKLIST_LABELS[task.task_type].lower(), "(enter fara nume pentru a incheia)")
    while True:
        name = input("nume: ").strip()
        if name == "":
            break
        minutes = read_field("minutes", 0)
        add_item(task, name, minutes)

def choose_task_type():
    for number, task_type in enumerate(TASK_TYPES, start=1):
        print(f"{number}. {type_names[task_type]}")
    print("0. inapoi")
    return choose_from_list(TASK_TYPES, "alege tipul: ")

def read_task_fields(current):
    data = {}
    for field in ("title", "subject", "deadline", "points", "difficulty"):
        data[field] = read_field(field, current.get(field))
    return data

def create_task(tasks):
    task_type = choose_task_type()
    if task_type is None:
        return
    data = read_task_fields({})
    data["task_type"] = task_type
    task = Task.model_validate(data)
    read_items(task)
    task.remaining_minutes = remaining_minutes(task, ask=True)
    try:
        add_task(tasks, task)
        print("task adaugat")
    except ValueError as error:
        show_error(error)

def edit_task(tasks, task):
    print("apasa enter pentru a pastra valoarea curenta")
    changes = read_task_fields(task.model_dump())
    changes["remaining_minutes"] = remaining_minutes(task, ask=True)
    try:
        update_task(tasks, task.id, changes)
        print("task modificat")
    except ValueError as error:
        show_error(error)

def delete_task(tasks, task):
    if confirm(f"stergi task-ul {task.title}?"):
        remove_task(tasks, task.id)
        print("task sters")

def change_status(tasks, task):
    set_done(tasks, task.id, not task.is_done)
    if task.is_done:
        print("task terminat")
    else:
        print("task redeschis")

def choose_item(task):
    if not task.checklist:
        print("adauga mai intai un element")
        return None
    return choose_from_list(task.checklist, "numarul elementului (0 pentru inapoi): ")

def toggle_task_item(tasks, task, item):
    toggle_item(task, item.id)
    if task.is_done and not item.done:
        set_done(tasks, task.id, False)
    task.remaining_minutes = remaining_minutes(task)

def change_item(tasks, task, option):
    if option == 2:
        old_count = len(task.checklist)
        read_items(task)
        if task.is_done and len(task.checklist) > old_count:
            set_done(tasks, task.id, False)
    else:
        item = choose_item(task)
        if item is None:
            return
        if option == 1:
            toggle_task_item(tasks, task, item)
            if not task.is_done and get_progress(task) == 1:
                if confirm("marchezi task-ul ca terminat?"):
                    set_done(tasks, task.id)
            return
        elif option == 3:
            if not confirm(f"stergi elementul {item.name}?"):
                return
            delete_item(task, item.id)
            if not task.checklist and item.minutes > 0:
                task.remaining_minutes = 0
        elif option == 4:
            item.name = read_field("name", item.name)
            item.minutes = read_field("minutes", item.minutes)

    task.remaining_minutes = remaining_minutes(task)

def edit_checklist(tasks, task):
    while True:
        print("\n" + task.title)
        show_checklist(task)
        print("minute ramase:", remaining_minutes(task))
        print("1. bifeaza sau debifeaza")
        print("2. adauga")
        print("3. sterge")
        print("4. modifica")
        print("0. inapoi")
        option = read_number("alege o optiune: ", 4)
        if option == 0:
            return
        change_item(tasks, task, option)
