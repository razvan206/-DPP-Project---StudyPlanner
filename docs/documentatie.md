# StudyPlanner: Software Architecture Description

## 1. Introduction

StudyPlanner is an organizer for students. It keeps track of homework, projects and exams, estimates how important each of them is on a given day, and distributes the remaining work over the next seven days according to the time the student has available.

The application is meant for a single user, on their own computer. It has no accounts or external services, and all data stays in local files.

**Main features**

- create, edit, delete, complete and reopen tasks, with specific fields for homework, projects and exams;
- a checklist for each task, with progress tracking;
- an automatic priority score, which can be replaced by a manually chosen level;
- filtering by status, subject and type, and sorting by deadline or priority;
- a weekly study plan, with a chart and text export;
- a dashboard with statistics, upcoming deadlines, progress per subject and weekly activity;
- a weekly calendar for selecting the hours available for study;
- configurable priority weights and subject multipliers.

Students can manage tasks and checklists, set their availability and generate a plan in either interface. The web interface also includes the dashboard, interactive calendar and priority settings.

## 2. System Overview

The system has three layers. Both interfaces use the same logic and the same files, so a task added in one of them can be opened in the other.

| Layer | Modules | Responsibility |
|---|---|---|
| Presentation | `app.py`, `pages/`, `main.py`, `ui.py`, `web_state.py` | displays data and reads user input |
| Logic | `models.py`, `validation.py`, `tasks.py`, `priority.py`, `planner.py`, `settings.py` | rules, calculations and data checks |
| Storage | `storage.py` | reads and writes JSON files |

**Technologies**

| Technology | Reason for choosing it |
|---|---|
| Python 3.11+ | the language required by the course |
| Pydantic | checks field types and limits, and converts objects to and from JSON data |
| Streamlit | allows most of the web interface to be written in Python |
| HTML, CSS, JavaScript | used only for the interactive availability calendar |
| Pandas, Altair | prepare and draw the study plan chart |
| pytest | automated tests |

**Design decisions**

- **Logic separated from the interface.** The modules in the logic layer do not read input or display anything. They receive data as parameters and report problems through exceptions, so they are easy to test and reuse.
- **JSON files instead of a database.** The amount of data is small and there is a single user, so files are sufficient and require no installation.
- **Computed priority.** The score is never saved, because it depends on the current date. It is recalculated whenever it is needed.

## 3. Detailed Component Design

### 3.1 Data model (`models.py`)

`Task` contains the title, subject, type, deadline, points (0–10), difficulty (1–5), remaining minutes, status, priority adjustments, type-specific details and a checklist. Each task and checklist item has a generated ID.

The same checklist stores requirements for homework, features for projects and chapters for exams. Each `CheckListItem` has a name, an estimate in minutes and a `done` flag. Checking an item sets `done_date` to today's date. Unchecking it clears the date.

Fields that exist only for one task type, such as the room of an exam, are stored in the `details` dictionary. `TYPE_FIELDS` lists the allowed fields and their types. The limits are also defined here, as constants.

### 3.2 Validation (`validation.py`) and task operations (`tasks.py`)

Pydantic checks the common fields. `validation.py` adds the checks it does not cover: the `parse_*` functions convert text into valid values, and `validate_details` compares the details with `TYPE_FIELDS`.

`tasks.py` contains the operations on tasks and checklists, along with filtering and sorting by deadline. Two tasks with the same title, subject, type and deadline are considered duplicates and are rejected. `update_task` builds and validates a new object before replacing the old one, so an invalid change does not affect the existing task.

### 3.3 Priority (`priority.py`, `settings.py`)

`final_score` returns a value between 0 and 100. It combines four factors, each between 0 and 1:

| Factor | Default weight | Calculation |
|---|---|---|
| Urgency (U) | 0.35 | `1 - days_left / 14`, limited to 0–1 |
| Importance (I) | 0.25 | `points / 10` |
| Difficulty (D) | 0.15 | `difficulty / 5` |
| Lack of time (L) | 0.25 | share of the remaining work that does not fit before the deadline |

```text
score = 100 * (0.35*U + 0.25*I + 0.15*D + 0.25*L) * subject_multiplier + type_bonus
```

The type bonus is 0 for homework, 3 for projects and 5 for exams. For example, a homework due in 7 days, with 8 points, difficulty 3 and enough available time, scores 17.5 + 20 + 9 + 0 = 46.5, which means medium priority. The levels are critical (from 80), high (from 60), medium (from 35) and low. A completed task always scores 0. A manually chosen level replaces the calculated score with a fixed one: 70, 45 or 20.

### 3.4 Study plan (`planner.py`)

`generate_plan` uses a greedy algorithm that works in blocks of 30 minutes. For each of the seven days, it:

1. calculates how many full blocks fit in the available time;
2. selects the unfinished tasks that have at least 30 minutes left and whose deadline has not passed;
3. sorts them by their priority on that day;
4. assigns blocks to the first task until it is finished, then moves on to the next one.

The function returns the blocks of each day and the work that could not be scheduled. It does not modify the tasks. The approach is simple, but it does not guarantee the best possible plan.

### 3.5 Storage (`storage.py`)

| File in `data/` | Content |
|---|---|
| `tasks.json` | tasks and their checklists |
| `availability.json` | available minutes for each day of the week, used by the plan |
| `availability_intervals.json` | the hours selected in the calendar, grouped by week |
| `settings.json` | priority weights and subject multipliers |

`load_tasks` validates each task and creates an empty checklist if the field is missing. For older exams, `move_chapters` imports chapters from `details["chapters"]`. It skips duplicate names, ignoring case and surrounding spaces, and preserves existing estimates and completion dates.

`save_json` writes to a temporary file before replacing the original. If saving the calendar intervals fails after the daily minutes have been updated, `save_calendar` restores the previous availability. The JSON files are excluded from Git because they contain personal data.

### 3.6 Interfaces

**Dashboard.** `app.py` defines the navigation menu and shows task counts, remaining study time, overdue tasks and deadlines for the next seven days. `web_state.py` keeps the task list in `st.session_state`. The **reincarca datele** button reloads changes saved from the console. Weekly activity includes items that are still checked and have a `done_date` between Monday and today.

**Checklist progress.** The console and dashboard use `ui.py` to calculate progress by estimated time. For a 30-minute reading and a 90-minute exercise, completing the reading gives 25% progress and leaves 90 minutes. If any estimate is missing, progress is based on the number of checked items and the student enters the remaining time manually. The task list page always counts checked items, so it shows 50% in this example. The dashboard averages task progress per subject, counting finished tasks as 100%.

**Availability calendar.** In `5_Availability.py`, dragging from an empty slot adds free time in 30-minute blocks. Dragging from a green slot removes time. Students can undo the last change before switching weeks. JavaScript sends the selection to Python, which merges adjacent intervals and saves them by week and day. If the selected date falls within the plan's seven-day window, Python also updates the daily total in `availability.json` using only complete blocks.

**Console.** `ui.py` displays the menus and validates input. After each menu action, `main.py` compares the tasks with a deep copy of the last saved list. It saves only when a task or checklist has changed. If no availability is saved, the console asks for daily minutes when the student requests a plan. Option 9 lets students change those values later.

## 4. Deployment and Testing

The application runs locally and requires Python 3.11 or newer.

```bash
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py    # web interface
python3 main.py                    # console interface
python3 -m pytest                  # tests
```

The automated tests cover the data model, validation, task operations, storage, priority, planning and the console menu. The study plan and settings pages are tested with Streamlit's `AppTest`, which runs a page without a browser. The dashboard, the task list, the add/edit form and the availability calendar are checked manually.

`tests/test_storage.py` uses temporary folders to test saving and reloading checklists, importing older exams, rejecting invalid data and preserving saved values after a failed write.

## 5. Conclusions

StudyPlanner covers the full path from recording a task to deciding when to work on it. Separating the logic from the interface allowed both versions to share the same rules. The team worked with Git and GitHub, using branches and pull requests.

**Team contributions**

| Member | Main areas of work |
|---|---|
| Răzvan | data model, validation, task operations, task list page, add/edit form |
| Alessia | JSON storage, console interface, web state, dashboard, availability calendar |
| Ana | priority score, study plan generation, priority settings, study plan and settings pages |

**Current limitations and future work**

- the plan gives the number of minutes per day, not exact hours;
- hours selected for later weeks are not used by the plan automatically when those weeks arrive;
- sessions marked as finished in the study plan do not reduce the remaining minutes of the task;
- the application supports a single user and does not synchronize data between devices;
- there are no deadline reminders and no calendar export.
