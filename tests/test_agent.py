"""Tests for the DayPilot agent loop and brain. Author: Aryanmouli Cherupalli"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from daypilot import Brain, DayPilot, understand_locally  # noqa: E402

DUMMY_KEY = "dummy" + "-value"


def make_agent(tmp_path):
    return DayPilot(tmp_path / "store.json", brain=Brain(api_key=""))


def test_add_task_understanding():
    intent = understand_locally("add task write the report for 45 minutes high priority")
    assert intent.tool == "add_task"
    assert intent.arguments == {"title": "write the report", "minutes": 45, "priority": "high"}


def test_add_task_hours():
    intent = understand_locally("add task deep work for 2 hours")
    assert intent.arguments["minutes"] == 120
    assert intent.arguments["priority"] == "medium"


def test_reminder_understanding():
    intent = understand_locally("remind me to call Sam at 6 pm")
    assert intent.tool == "add_reminder"
    assert intent.arguments == {"text": "call Sam", "when": "6 pm"}


def test_plan_understanding():
    intent = understand_locally("plan my day from 9 am to 5 pm")
    assert intent.tool == "plan_my_day"
    assert intent.arguments == {"start": "9 am", "end": "5 pm"}


def test_unknown_command_falls_back_to_help():
    intent = understand_locally("sing me a song about the moon")
    assert intent.tool == "help"


def test_agent_loop_reports_steps(tmp_path):
    agent = make_agent(tmp_path)
    result = agent.handle("add task write the report for 45 minutes high priority")
    assert any(step.startswith("Understood:") for step in result.steps)
    assert any(step.startswith("Plan: call add_task") for step in result.steps)
    assert "Added task 1" in result.report


def test_multi_command_runs_in_order(tmp_path):
    agent = make_agent(tmp_path)
    result = agent.handle("add task first job for 30 minutes and then list tasks")
    assert "Added task 1" in result.report
    assert "first job" in result.report


def test_complete_task_flow(tmp_path):
    agent = make_agent(tmp_path)
    agent.handle("add task ship it for 30 minutes")
    result = agent.handle("complete task 1")
    assert "Done: ship it" in result.report
    assert "no open tasks" in agent.handle("list tasks").report


def test_notes_round_trip(tmp_path):
    agent = make_agent(tmp_path)
    agent.handle("note: the gate code changed")
    assert "gate code" in agent.handle("search notes for gate").report
    assert "No notes matched" in agent.handle("search notes for zebra").report


def test_demo_mode_label_without_key():
    assert "Demo mode" in Brain(api_key="").mode_label


def test_model_brain_validates_tool_names():
    def fake_transport(url, payload, headers):
        assert headers["Authorization"].startswith("Bearer ")
        content = json.dumps({"tool": "delete_everything", "arguments": {}})
        return {"choices": [{"message": {"content": content}}]}

    brain = Brain(api_key=DUMMY_KEY, transport=fake_transport)
    intent = brain.understand("list tasks")
    assert intent.tool == "list_tasks"  # fell back to the local brain


def test_model_brain_accepts_known_tool():
    def fake_transport(url, payload, headers):
        content = json.dumps({"tool": "briefing", "arguments": {}})
        return {"choices": [{"message": {"content": content}}]}

    brain = Brain(api_key=DUMMY_KEY, transport=fake_transport)
    assert brain.understand("how does today look").tool == "briefing"
