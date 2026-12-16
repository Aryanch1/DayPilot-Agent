"""Tests for the DayPilot planner. Author: Aryanmouli Cherupalli"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from daypilot.planner import format_clock, parse_clock, plan_day  # noqa: E402
from daypilot.store import Task  # noqa: E402


def test_parse_clock_variants():
    assert parse_clock("9 am") == 540
    assert parse_clock("5 pm") == 1020
    assert parse_clock("5:30 pm") == 1050
    assert parse_clock("17:00") == 1020
    assert parse_clock("12 am") == 0
    assert parse_clock("12 pm") == 720


def test_parse_clock_rejects_bad_time():
    with pytest.raises(ValueError):
        parse_clock("25:99")


def test_format_clock():
    assert format_clock(540) == "9:00 AM"
    assert format_clock(1020) == "5:00 PM"


def test_high_priority_scheduled_first():
    tasks = [
        Task(id=1, title="low job", minutes=30, priority="low"),
        Task(id=2, title="urgent job", minutes=30, priority="high"),
    ]
    plan = plan_day(tasks)
    assert plan.blocks[0].label == "urgent job"
    assert plan.focus_minutes == 60


def test_overflow_is_reported_not_dropped():
    tasks = [Task(id=1, title="huge job", minutes=600, priority="high")]
    plan = plan_day(tasks, start_minute=540, end_minute=1020)
    assert plan.overflow[0].title == "huge job"
    assert "Did not fit" in plan.render()


def test_break_after_long_focus():
    tasks = [
        Task(id=1, title="deep work", minutes=90, priority="high"),
        Task(id=2, title="email", minutes=30, priority="medium"),
    ]
    plan = plan_day(tasks)
    assert [block.kind for block in plan.blocks] == ["task", "break", "task"]


def test_done_tasks_are_not_scheduled():
    tasks = [Task(id=1, title="finished", minutes=30, done=True)]
    plan = plan_day(tasks)
    assert plan.blocks == []
    assert "clear" in plan.render()


def test_end_before_start_rejected():
    with pytest.raises(ValueError):
        plan_day([], start_minute=1020, end_minute=540)
