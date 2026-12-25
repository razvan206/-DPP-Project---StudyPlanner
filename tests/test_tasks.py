from datetime import date

import pytest

from studyplanner.models import Task
from studyplanner.tasks import (
    add_item,
    add_task,
    delete_item,
    filter_by_status,
    filter_by_subject,
    filter_by_type,
    find_item,
    find_task,
    get_progress,
    remove_task,
    set_done,
    sort_by_deadline,
    toggle_item,
    update_task,
)


def make_task(**kwargs):
    values = {
        "title": "Tema 1",
        "subject": "DPP",
        "task_type": "homework",
        "deadline": date(2027, 1, 10),
        "points": 1.5,
        "difficulty": 4,
        "remaining_minutes": 180,
    }
    values.update(kwargs)
    return Task(**values)


def test_add_task():
    tasks = []
    task = make_task()
    add_task(tasks, task)
    assert tasks == [task]


def test_add_duplicate_is_rejected():
    tasks = [make_task()]
    with pytest.raises(ValueError):
        add_task(tasks, make_task(title=" tema 1 ", remaining_minutes=30))
    assert len(tasks) == 1


def test_add_same_title_with_other_deadline():
    tasks = [make_task()]
    add_task(tasks, make_task(deadline=date(2027, 1, 20)))
    assert len(tasks) == 2


def test_add_task_with_wrong_details():
    tasks = []
    with pytest.raises(ValueError):
        add_task(tasks, make_task(details={"room": "C2"}))
    assert tasks == []


def test_find_task():
    first, second = make_task(), make_task(title="Tema 2")
    assert find_task([first, second], second.id) is second


def test_find_unknown_task():
    with pytest.raises(ValueError):
        find_task([make_task()], "inexistent")


def test_remove_task():
    first, second = make_task(), make_task(title="Tema 2")
    tasks = [first, second]
    remove_task(tasks, first.id)
    assert tasks == [second]


def test_set_done_and_reopen():
    task = make_task()
    set_done([task], task.id)
    assert task.is_done is True
    set_done([task], task.id, done=False)
    assert task.is_done is False


def test_add_item():
    task = make_task()
    add_item(task, "Cerinta 1", 30)
    assert len(task.checklist) == 1
    assert task.checklist[0].name == "Cerinta 1"
    assert task.checklist[0].minutes == 30


@pytest.mark.parametrize("name, minutes", [("  ", 0), ("Cerinta 1", -1)])
def test_add_invalid_item(name, minutes):
    task = make_task()
    with pytest.raises(ValueError):
        add_item(task, name, minutes)
    assert task.checklist == []


def test_toggle_item_twice():
    task = make_task()
    add_item(task, "Cerinta 1")
    item = task.checklist[0]
    toggle_item(task, item.id)
    assert item.done is True
    assert item.done_date == date.today()
    toggle_item(task, item.id)
    assert item.done is False
    assert item.done_date is None


def test_delete_item():
    task = make_task()
    add_item(task, "Cerinta 1")
    delete_item(task, task.checklist[0].id)
    assert task.checklist == []


def test_find_unknown_item():
    with pytest.raises(ValueError):
        find_item(make_task(), "inexistent")


def test_progress():
    task = make_task()
    assert get_progress(task) == 0.0
    add_item(task, "Cerinta 1")
    add_item(task, "Cerinta 2")
    toggle_item(task, task.checklist[0].id)
    assert get_progress(task) == 0.5
    toggle_item(task, task.checklist[1].id)
    assert get_progress(task) == 1.0


def test_filters():
    homework = make_task()
    exam = make_task(subject="POO", task_type="exam", status="done")
    tasks = [homework, exam]
    assert filter_by_status(tasks, "done") == [exam]
    assert filter_by_type(tasks, "homework") == [homework]
    assert filter_by_subject(tasks, " poo ") == [exam]
    assert filter_by_subject(tasks, "Fizica") == []


def test_sort_by_deadline():
    late = make_task(deadline=date(2027, 1, 20))
    early = make_task(deadline=date(2027, 1, 5))
    tasks = [late, early]
    assert sort_by_deadline(tasks) == [early, late]
    assert tasks == [late, early]


def test_update_task():
    task = make_task()
    tasks = [task]
    update_task(tasks, task.id, {"title": "Tema 2", "difficulty": 5})
    assert tasks[0].title == "Tema 2"
    assert tasks[0].difficulty == 5
    assert tasks[0].subject == "DPP"
    assert tasks[0].id == task.id


def test_update_cannot_change_id():
    task = make_task()
    tasks = [task]
    update_task(tasks, task.id, {"id": "alt_id"})
    assert tasks[0].id == task.id


@pytest.mark.parametrize("changes", [
    {"title": "Tema 2"},
    {"difficulty": 99},
    {"task_type": "exam", "details": {"link": "abc"}},
])
def test_invalid_update_changes_nothing(changes):
    first, second = make_task(), make_task(title="Tema 2")
    tasks = [first, second]
    with pytest.raises(ValueError):
        update_task(tasks, first.id, changes)
    assert tasks == [first, second]
