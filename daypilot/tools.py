"""The tool set DayPilot can actually call.

Every tool returns a plain sentence the agent can report back, and every
tool is listed in TOOLS so the agent loop can validate a planned call
before it runs anything.

Author: Aryanmouli Cherupalli
"""

from __future__ import annotations

import ast
import operator
from datetime import datetime

from .planner import parse_clock, plan_day
from .store import Store


class Tools:
    def __init__(self, store: Store) -> None:
        self.store = store

    def add_task(self, title: str, minutes: int = 30, priority: str = "medium") -> str:
        task = self.store.add_task(title, minutes=minutes, priority=priority)
        return (
            f"Added task {task.id}: {task.title} "
            f"({task.minutes} minutes, {task.priority} priority)."
        )

    def list_tasks(self) -> str:
        open_tasks = self.store.open_tasks()
        if not open_tasks:
            return "You have no open tasks."
        lines = ["Open tasks:"]
        for task in open_tasks:
            lines.append(
                f"  {task.id}. {task.title} ({task.minutes} minutes, {task.priority} priority)"
            )
        return "\n".join(lines)

    def complete_task(self, task_id: int) -> str:
        task = self.store.complete_task(int(task_id))
        remaining = len(self.store.open_tasks())
        return f"Done: {task.title}. {remaining} open task(s) left."

    def add_note(self, text: str) -> str:
        note = self.store.add_note(text)
        return f"Saved note {note.id}: {note.text}"

    def search_notes(self, query: str = "") -> str:
        notes = self.store.search_notes(query)
        if not notes:
            return "No notes matched." if query else "You have no notes yet."
        lines = ["Notes:"]
        lines.extend(f"  {note.id}. {note.text}" for note in notes)
        return "\n".join(lines)

    def add_reminder(self, text: str, when: str) -> str:
        reminder = self.store.add_reminder(text, when)
        return f"Reminder {reminder.id} set for {reminder.when}: {reminder.text}"

    def list_reminders(self) -> str:
        if not self.store.reminders:
            return "You have no reminders."
        lines = ["Reminders:"]
        lines.extend(f"  {item.id}. {item.when}: {item.text}" for item in self.store.reminders)
        return "\n".join(lines)

    def plan_my_day(self, start: str = "9 am", end: str = "5 pm") -> str:
        plan = plan_day(
            self.store.tasks,
            start_minute=parse_clock(start),
            end_minute=parse_clock(end),
        )
        return plan.render()

    def briefing(self) -> str:
        now = datetime.now()
        open_tasks = self.store.open_tasks()
        high = [task for task in open_tasks if task.priority == "high"]
        lines = [f"Briefing for {now.strftime('%A, %B %d, %Y')} at {now.strftime('%I:%M %p')}."]
        lines.append(f"Open tasks: {len(open_tasks)}. High priority: {len(high)}.")
        if high:
            lines.append("Start with: " + ", ".join(task.title for task in high) + ".")
        lines.append(f"Reminders saved: {len(self.store.reminders)}. Notes saved: {len(self.store.notes)}.")
        if open_tasks:
            lines.append(self.plan_my_day())
        return "\n".join(lines)

    def calculate(self, expression: str) -> str:
        result = safe_calculate(expression)
        if isinstance(result, float) and result.is_integer():
            result = int(result)
        return f"{expression.strip()} = {result}"

    def help(self) -> str:
        return (
            "Try saying:\n"
            "  add task write the report for 45 minutes high priority\n"
            "  plan my day from 9 am to 5 pm\n"
            "  remind me to call Sam at 6 pm\n"
            "  note: the gate code changed\n"
            "  search notes for gate\n"
            "  list tasks\n"
            "  complete task 1\n"
            "  calculate 12 * 8 + 5\n"
            "  brief me"
        )


TOOL_NAMES = {
    "add_task",
    "list_tasks",
    "complete_task",
    "add_note",
    "search_notes",
    "add_reminder",
    "list_reminders",
    "plan_my_day",
    "briefing",
    "calculate",
    "help",
}

_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def safe_calculate(expression: str) -> float:
    """Evaluate arithmetic only. Names, calls and attributes are rejected."""
    tree = ast.parse(expression.strip(), mode="eval")

    def evaluate(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
            return _OPERATORS[type(node.op)](evaluate(node.left), evaluate(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPERATORS:
            return _OPERATORS[type(node.op)](evaluate(node.operand))
        raise ValueError("I can only calculate plain arithmetic.")

    return evaluate(tree)
