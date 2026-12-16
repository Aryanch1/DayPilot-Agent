"""Understanding plain language commands.

DayPilot runs fully offline with a local rule based brain. That is the
clearly labelled demo mode: no model key is needed and nothing leaves
the machine. If GEMINI_API_KEY is set in the environment, Google
Gemini classifies is asked to classify the command into
the same small intent shape, and any failure falls back to the local
brain. The key is read from the environment only and is never stored.

Author: Aryanmouli Cherupalli
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from dataclasses import dataclass, field
from typing import Callable

from .tools import TOOL_NAMES


@dataclass(frozen=True)
class Intent:
    tool: str
    arguments: dict = field(default_factory=dict)
    understood: str = ""


_DURATION = re.compile(r"\bfor\s+(\d+)\s*(minutes?|mins?|hours?|hrs?)\b", re.IGNORECASE)
_PRIORITY = re.compile(r"\b(high|medium|low)\s+priority\b", re.IGNORECASE)


def _clean_title(text: str) -> str:
    text = _DURATION.sub("", text)
    text = _PRIORITY.sub("", text)
    text = re.sub(r"\s+", " ", text).strip(" .")
    return text


def understand_locally(command: str) -> Intent:
    """Map one plain language command to one validated tool call."""
    text = command.strip()
    lowered = text.lower().strip(" .")

    if lowered in {"help", "what can you do", "commands"}:
        return Intent("help", {}, "You asked what I can do.")
    if lowered in {"brief me", "briefing", "good morning", "what is my day", "my briefing"}:
        return Intent("briefing", {}, "You asked for a briefing.")
    if lowered in {"list tasks", "show tasks", "my tasks", "what are my tasks"}:
        return Intent("list_tasks", {}, "You asked for your open tasks.")
    if lowered in {"list reminders", "show reminders", "my reminders"}:
        return Intent("list_reminders", {}, "You asked for your reminders.")
    if lowered in {"list notes", "show notes", "my notes"}:
        return Intent("search_notes", {"query": ""}, "You asked for your notes.")

    match = re.match(r"(?:complete|finish|done with)\s+task\s+(\d+)$", lowered)
    if match:
        return Intent(
            "complete_task",
            {"task_id": int(match.group(1))},
            f"You want task {match.group(1)} marked done.",
        )

    match = re.match(r"(?:plan my day|plan the day|plan today)(?:\s+from\s+(.+?)\s+to\s+(.+))?$", lowered)
    if match:
        start = (match.group(1) or "9 am").strip()
        end = (match.group(2) or "5 pm").strip()
        return Intent(
            "plan_my_day",
            {"start": start, "end": end},
            f"You want a plan from {start} to {end}.",
        )

    match = re.match(r"remind me to\s+(.+?)\s+at\s+(.+)$", text, re.IGNORECASE)
    if match:
        return Intent(
            "add_reminder",
            {"text": match.group(1).strip(" ."), "when": match.group(2).strip(" .")},
            "You want a reminder saved.",
        )

    match = re.match(r"(?:note|remember)(?:\s+that)?[:\s]+(.+)$", text, re.IGNORECASE)
    if match and not lowered.startswith("remember to"):
        return Intent("add_note", {"text": match.group(1).strip()}, "You want a note saved.")

    match = re.match(r"search notes(?:\s+for)?\s+(.+)$", text, re.IGNORECASE)
    if match:
        return Intent(
            "search_notes",
            {"query": match.group(1).strip(" .")},
            "You want to search your notes.",
        )

    match = re.match(r"(?:calculate|what is|compute)\s+([0-9][0-9\s+\-*/().%]*)$", lowered)
    if match:
        return Intent(
            "calculate",
            {"expression": match.group(1).strip()},
            "You want a calculation.",
        )

    match = re.match(r"(?:add task|add a task|new task|task)[:\s]+(.+)$", text, re.IGNORECASE)
    if match:
        raw = match.group(1)
        minutes = 30
        duration = _DURATION.search(raw)
        if duration:
            amount = int(duration.group(1))
            minutes = amount * 60 if duration.group(2).lower().startswith(("hour", "hr")) else amount
        priority_match = _PRIORITY.search(raw)
        priority = priority_match.group(1).lower() if priority_match else "medium"
        title = _clean_title(raw)
        if title:
            return Intent(
                "add_task",
                {"title": title, "minutes": minutes, "priority": priority},
                f"You want a {minutes} minute {priority} priority task added.",
            )

    return Intent(
        "help",
        {},
        "I did not understand that command yet, so here is what I can do.",
    )


Transport = Callable[[str, dict, dict], dict]


def _default_transport(url: str, payload: dict, headers: dict) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310 - fixed https base
        return json.loads(response.read().decode("utf-8"))


class Brain:
    """Local brain by default, optional model brain when a key is present."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        transport: Transport | None = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.environ.get("GEMINI_API_KEY", "") or os.environ.get("DAYPILOT_AI_API_KEY", "")
        self.base_url = (
            base_url or os.environ.get("DAYPILOT_AI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")
        ).rstrip("/")
        self.model = model or os.environ.get("DAYPILOT_AI_MODEL", "gemini-3.5-flash-lite")
        self.transport = transport or _default_transport

    @property
    def mode_label(self) -> str:
        if self.api_key:
            return f"Model mode: {self.model} classifies commands, tools run locally."
        return "Demo mode: local brain, no model key set, nothing leaves this machine."

    def understand(self, command: str) -> Intent:
        if not self.api_key:
            return understand_locally(command)
        try:
            return self._understand_with_model(command)
        except Exception:
            return understand_locally(command)

    def _understand_with_model(self, command: str) -> Intent:
        prompt = (
            "Classify this personal assistant command. Reply with JSON only: "
            '{"tool": "<one tool name>", "arguments": {...}}. '
            f"Tool names: {sorted(TOOL_NAMES)}. "
            "add_task arguments: title, minutes, priority. "
            "plan_my_day arguments: start, end. "
            "add_reminder arguments: text, when. "
            "add_note and search_notes arguments: text or query. "
            "complete_task arguments: task_id. calculate arguments: expression. "
            f"Command: {command}"
        )
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
        }
        headers = {"Authorization": f"Bearer {self.api_key}"}
        reply = self.transport(f"{self.base_url}/chat/completions", payload, headers)
        content = reply["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        tool = parsed["tool"]
        if tool not in TOOL_NAMES:
            raise ValueError("Model named an unknown tool.")
        arguments = parsed.get("arguments") or {}
        if not isinstance(arguments, dict):
            raise ValueError("Model arguments were not an object.")
        return Intent(tool, arguments, "The model classified your command.")
