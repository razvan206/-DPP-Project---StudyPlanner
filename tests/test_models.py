from datetime import date

import pytest
from pydantic import ValidationError

from studyplanner.models import (
    MAX_DIFFICULTY,
    MAX_MANUAL_BOOST,
    MAX_POINTS,
    MIN_DIFFICULTY,
    MIN_MANUAL_BOOST,
    MIN_POINTS,
    TASK_TYPES,
    TYPE_FIELDS,
    CheckListItem,
    Task,
    generate_template,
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


@pytest.mark.parametrize("task_type", TASK_TYPES)
def test_template_has_all_fields(task_type):
    template = generate_template(task_type)
    assert template.keys() == TYPE_FIELDS[task_type].keys()


def test_template_unknown_type():
    with pytest.raises(ValueError):
        generate_template("examen")


def test_templates_do_not_share_lists():
    first = generate_template("project")
    second = generate_template("project")
    first["classmates"].append("Ana")
    assert second["classmates"] == []


def test_task_defaults():
    task = make_task()
    assert task.status == "todo"
    assert task.manual_boost == 0
    assert task.pinned_level is None
    assert task.details == {}
    assert task.checklist == []


def test_checklist_item_defaults():
    item = CheckListItem(name="Cerinta 1")
    assert item.done is False
    assert item.done_date is None
    assert item.minutes == 0


def test_ids_are_different():
    assert make_task().id != make_task().id


def test_is_done_follows_status():
    task = make_task()
    assert task.is_done is False
    task.status = "done"
    assert task.is_done is True


@pytest.mark.parametrize("field, value", [
    ("task_type", "examen"),
    ("status", "gata"),
    ("pinned_level", "urgent"),
    ("points", MIN_POINTS - 1),
    ("points", MAX_POINTS + 1),
    ("difficulty", MIN_DIFFICULTY - 1),
    ("difficulty", MAX_DIFFICULTY + 1),
    ("manual_boost", MIN_MANUAL_BOOST - 1),
    ("manual_boost", MAX_MANUAL_BOOST + 1),
    ("remaining_minutes", -1),
])
def test_invalid_values_are_rejected(field, value):
    with pytest.raises(ValidationError) as error:
        make_task(**{field: value})
    assert error.value.errors()[0]["loc"] == (field,)


@pytest.mark.parametrize("field, value", [
    ("points", MIN_POINTS),
    ("points", MAX_POINTS),
    ("difficulty", MIN_DIFFICULTY),
    ("difficulty", MAX_DIFFICULTY),
    ("remaining_minutes", 0),
])
def test_limits_are_accepted(field, value):
    task = make_task(**{field: value})
    assert getattr(task, field) == value


def test_invalid_assignment_is_rejected():
    task = make_task()
    with pytest.raises(ValidationError):
        task.difficulty = MAX_DIFFICULTY + 1
    assert task.difficulty == 4


def test_checklist_item_negative_minutes():
    with pytest.raises(ValidationError):
        CheckListItem(name="Cerinta 1", minutes=-1)


def test_json_round_trip():
    task = make_task()
    back = Task.model_validate_json(task.model_dump_json())
    assert back == task


@pytest.mark.parametrize("task_type", TASK_TYPES)
def test_json_round_trip_full(task_type):
    task = make_task(
        task_type=task_type,
        pinned_level="high",
        details=generate_template(task_type),
        checklist=[
            CheckListItem(
                name="Cerinta 1",
                done=True,
                done_date=date(2027, 1, 5),
                minutes=30,
            )
        ],
    )
    back = Task.model_validate_json(task.model_dump_json())
    assert back == task


def test_old_checklist_item_without_done_date():
    item = CheckListItem.model_validate({"name": "Cerinta 1", "done": True})
    assert item.done is True
    assert item.done_date is None
