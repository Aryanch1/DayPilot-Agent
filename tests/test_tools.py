"""Tests for DayPilot tools and store. Author: Aryanmouli Cherupalli"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from daypilot.store import Store  # noqa: E402
from daypilot.tools import Tools, safe_calculate  # noqa: E402


def test_store_persists_across_loads(tmp_path):
    path = tmp_path / "store.json"
    store = Store.load(path)
    store.add_task("write tests", minutes=40, priority="high")
    store.add_note("remember the milk")
    reloaded = Store.load(path)
    assert reloaded.tasks[0].title == "write tests"
    assert reloaded.notes[0].text == "remember the milk"


def test_store_rejects_bad_task(tmp_path):
    store = Store.load(tmp_path / "store.json")
    with pytest.raises(ValueError):
        store.add_task("   ")
    with pytest.raises(ValueError):
        store.add_task("job", minutes=0)
    with pytest.raises(ValueError):
        store.add_task("job", priority="urgent")


def test_complete_unknown_task_raises(tmp_path):
    tools = Tools(Store.load(tmp_path / "store.json"))
    with pytest.raises(ValueError):
        tools.complete_task(99)


def test_calculate_arithmetic():
    assert safe_calculate("12 * 8 + 5") == 101
    assert safe_calculate("(3 + 4) * 2") == 14


def test_calculate_rejects_code():
    with pytest.raises(ValueError):
        safe_calculate("__import__('os').system('ls')")
    with pytest.raises(ValueError):
        safe_calculate("open('secret.txt')")


def test_briefing_counts(tmp_path):
    tools = Tools(Store.load(tmp_path / "store.json"))
    tools.add_task("urgent job", minutes=30, priority="high")
    tools.add_reminder("call Sam", "6 pm")
    briefing = tools.briefing()
    assert "Open tasks: 1" in briefing
    assert "High priority: 1" in briefing
    assert "urgent job" in briefing
