from datetime import date, timedelta

import pytest

from studyplanner.models import Task
from studyplanner.priority import (
    auto_score,
    days_left,
    explain,
    factors,
    final_score,
    is_overdue,
    level,
    sort_by_priority,
)
from studyplanner.settings import DEFAULT_AVAILABILITY, DEFAULT_WEIGHTS, normalize_weights

TODAY = date(2027, 1, 4)


def make_task(**changes):
    values = {
        "title": "Tema POO",
        "subject": "POO",
        "task_type": "homework",
        "deadline": TODAY + timedelta(days=2),
        "points": 7,
        "difficulty": 4,
        "remaining_minutes": 180,
    }
    values.update(changes)
    return Task(**values)


def test_days_left_and_overdue_boundaries():
    assert days_left(make_task(deadline=TODAY), TODAY) == 0
    assert not is_overdue(make_task(deadline=TODAY), TODAY)
    assert is_overdue(make_task(deadline=TODAY - timedelta(days=1)), TODAY)
    assert not is_overdue(make_task(deadline=TODAY - timedelta(days=1), status="done"), TODAY)


def test_factors_are_between_zero_and_one():
    task = make_task(deadline=TODAY + timedelta(days=14))
    result = factors(task, TODAY, DEFAULT_AVAILABILITY)
    assert result["U"] == 0
    assert all(0 <= value <= 1 for value in result.values())


def test_due_today_has_maximum_urgency():
    result = factors(make_task(deadline=TODAY), TODAY, DEFAULT_AVAILABILITY)
    assert result["U"] == 1


def test_auto_score_adds_type_bonus_and_clamps():
    task = make_task(
        task_type="exam",
        deadline=TODAY,
        points=10,
        difficulty=5,
        remaining_minutes=1200,
    )
    assert auto_score(task, TODAY, DEFAULT_AVAILABILITY) == 100


def test_manual_boost_is_applied_and_clamped():
    task = make_task(manual_boost=2)
    assert final_score(task, TODAY, DEFAULT_AVAILABILITY) == min(
        100, auto_score(task, TODAY, DEFAULT_AVAILABILITY) + 20
    )
    assert final_score(make_task(manual_boost=3, deadline=TODAY), TODAY) <= 100


def test_pinned_level_overrides_automatic_score():
    task = make_task(pinned_level="low", manual_boost=3, deadline=TODAY)
    assert final_score(task, TODAY) == 20
    assert level(final_score(task, TODAY)) == "Mica"


def test_sort_by_priority_has_repeatable_tie_breaks():
    tasks = [
        make_task(title="Zeta", deadline=TODAY, difficulty=4),
        make_task(title="Beta", deadline=TODAY, difficulty=4),
        make_task(title="Earlier", deadline=TODAY - timedelta(days=1), difficulty=3),
    ]
    first = sort_by_priority(tasks, TODAY)
    second = sort_by_priority(list(reversed(tasks)), TODAY)
    assert [task.id for task in first] == [task.id for task in second]


def test_explain_returns_weight_contributions():
    result = explain(make_task(), TODAY, DEFAULT_AVAILABILITY)
    assert set(result["factors"]) == set(DEFAULT_WEIGHTS)
    assert set(result["contributions"]) == set(DEFAULT_WEIGHTS)
    assert result["final_score"] == result["automatic_score"]


def test_weights_are_normalized_and_reject_all_zero():
    normalized = normalize_weights({"U": 1, "I": 1, "D": 1, "L": 1})
    assert sum(normalized.values()) == pytest.approx(1)
    with pytest.raises(ValueError):
        normalize_weights({"U": 0, "I": 0, "D": 0, "L": 0})


def test_default_weights_are_not_modified():
    normalize_weights({"U": 1})
    assert sum(DEFAULT_WEIGHTS.values()) == pytest.approx(1)