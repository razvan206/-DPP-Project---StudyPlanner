from datetime import date

import pytest

from studyplanner.models import (
    MAX_DIFFICULTY,
    MAX_MANUAL_BOOST,
    MAX_POINTS,
    MIN_DIFFICULTY,
    MIN_MANUAL_BOOST,
    TASK_TYPES,
    generate_template,
)
from studyplanner.validation import (
    check_manual_boost,
    parse_date,
    parse_difficulty,
    parse_minutes,
    parse_points,
    parse_task_type,
    parse_text,
    validate_details,
)


@pytest.mark.parametrize("function, text, expected", [
    (parse_text, "  Tema 1 ", "Tema 1"),
    (parse_task_type, " Exam ", "exam"),
    (parse_date, "2027-01-10", date(2027, 1, 10)),
    (parse_points, "1.5", 1.5),
    (parse_points, "1,5", 1.5),
    (parse_points, str(MAX_POINTS), MAX_POINTS),
    (parse_difficulty, str(MIN_DIFFICULTY), MIN_DIFFICULTY),
    (parse_difficulty, str(MAX_DIFFICULTY), MAX_DIFFICULTY),
    (parse_minutes, "0", 0),
])
def test_parse_valid(function, text, expected):
    assert function(text) == expected


@pytest.mark.parametrize("function, text", [
    (parse_text, "   "),
    (parse_task_type, "examen"),
    (parse_date, "10.01.2027"),
    (parse_date, "2027-02-30"),
    (parse_points, "abc"),
    (parse_points, "nan"),
    (parse_points, str(MAX_POINTS + 1)),
    (parse_difficulty, "4.5"),
    (parse_difficulty, str(MIN_DIFFICULTY - 1)),
    (parse_difficulty, str(MAX_DIFFICULTY + 1)),
    (parse_minutes, "-1"),
])
def test_parse_invalid(function, text):
    with pytest.raises(ValueError):
        function(text)


@pytest.mark.parametrize("value", [MIN_MANUAL_BOOST - 1, MAX_MANUAL_BOOST + 1])
def test_manual_boost_outside_limits(value):
    with pytest.raises(ValueError):
        check_manual_boost(value)


@pytest.mark.parametrize("task_type", TASK_TYPES)
def test_template_is_valid(task_type):
    validate_details(task_type, generate_template(task_type))


@pytest.mark.parametrize("task_type, details", [
    ("homework", {"hard_deadline": "2027-01-10"}),
    ("exam", {"min_grade_to_pass": 5}),
])
def test_valid_details(task_type, details):
    validate_details(task_type, details)


@pytest.mark.parametrize("task_type, details", [
    ("examen", {}),
    ("exam", {"link": "abc"}),
    ("homework", {"number": "3"}),
    ("homework", {"number": True}),
    ("homework", {"number": -1}),
    ("project", {"classmates": "Ana"}),
])
def test_invalid_details(task_type, details):
    with pytest.raises(ValueError):
        validate_details(task_type, details)


def test_wrong_date_message_contains_field_name():
    with pytest.raises(ValueError, match="soft_deadline"):
        validate_details("homework", {"soft_deadline": "maine"})
