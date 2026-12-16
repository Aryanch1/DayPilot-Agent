"""The DayPilot agent loop: understand, plan, use tools, report back.

Author: Aryanmouli Cherupalli
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .brain import Brain, Intent
from .store import Store
from .tools import TOOL_NAMES, Tools


@dataclass
class AgentResult:
    command: str
    steps: list[str] = field(default_factory=list)
    report: str = ""

    def render(self, show_steps: bool = True) -> str:
        lines: list[str] = []
        if show_steps:
            lines.extend(f"  {step}" for step in self.steps)
        lines.append(self.report)
        return "\n".join(lines)


class DayPilot:
    """A Jarvis style personal assistant core that plans your day."""

    def __init__(self, store_path: str | Path, brain: Brain | None = None) -> None:
        self.store = Store.load(store_path)
        self.tools = Tools(self.store)
        self.brain = brain or Brain()

    @property
    def mode_label(self) -> str:
        return self.brain.mode_label

    def handle(self, command: str) -> AgentResult:
        """Run one command, or several joined with 'and then' or ';'."""
        parts = [part.strip() for part in re.split(r"\s+and then\s+|;", command) if part.strip()]
        if not parts:
            return AgentResult(command, ["Understood: an empty command."], "Say 'help' to begin.")
        steps: list[str] = []
        reports: list[str] = []
        for part in parts:
            intent = self.brain.understand(part)
            steps.append(f"Understood: {intent.understood}")
            steps.append(f"Plan: call {intent.tool} with {intent.arguments or 'no arguments'}.")
            report = self._run(intent)
            steps.append(f"Tool {intent.tool} finished.")
            reports.append(report)
        return AgentResult(command=command, steps=steps, report="\n".join(reports))

    def _run(self, intent: Intent) -> str:
        if intent.tool not in TOOL_NAMES:
            return f"I do not have a tool called {intent.tool}."
        tool = getattr(self.tools, intent.tool)
        try:
            return str(tool(**intent.arguments))
        except TypeError:
            return f"I could not run {intent.tool} with those details. Say 'help' for examples."
        except ValueError as error:
            return str(error)
