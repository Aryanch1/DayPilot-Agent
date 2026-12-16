"""Local JSON store for DayPilot tasks, notes and reminders.

Author: Aryanmouli Cherupalli
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Task:
    id: int
    title: str
    minutes: int = 30
    priority: str = "medium"
    done: bool = False


@dataclass
class Note:
    id: int
    text: str


@dataclass
class Reminder:
    id: int
    text: str
    when: str


@dataclass
class Store:
    """A tiny durable store. Writes are atomic so a crash cannot corrupt it."""

    path: Path
    tasks: list[Task] = field(default_factory=list)
    notes: list[Note] = field(default_factory=list)
    reminders: list[Reminder] = field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path) -> "Store":
        path = Path(path).expanduser()
        if not path.exists():
            return cls(path=path)
        raw = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            path=path,
            tasks=[Task(**item) for item in raw.get("tasks", [])],
            notes=[Note(**item) for item in raw.get("notes", [])],
            reminders=[Reminder(**item) for item in raw.get("reminders", [])],
        )

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "tasks": [asdict(item) for item in self.tasks],
            "notes": [asdict(item) for item in self.notes],
            "reminders": [asdict(item) for item in self.reminders],
        }
        fd, tmp_name = tempfile.mkstemp(dir=str(self.path.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2)
                handle.write("\n")
            os.replace(tmp_name, self.path)
        except BaseException:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise

    @staticmethod
    def _next_id(items: list) -> int:
        return max((item.id for item in items), default=0) + 1

    def add_task(self, title: str, minutes: int = 30, priority: str = "medium") -> Task:
        title = title.strip()
        if not title:
            raise ValueError("A task needs a title.")
        if minutes <= 0:
            raise ValueError("Task minutes must be positive.")
        if priority not in {"high", "medium", "low"}:
            raise ValueError("Priority must be high, medium or low.")
        task = Task(id=self._next_id(self.tasks), title=title, minutes=minutes, priority=priority)
        self.tasks.append(task)
        self.save()
        return task

    def complete_task(self, task_id: int) -> Task:
        for task in self.tasks:
            if task.id == task_id:
                task.done = True
                self.save()
                return task
        raise ValueError(f"No task with id {task_id}.")

    def open_tasks(self) -> list[Task]:
        return [task for task in self.tasks if not task.done]

    def add_note(self, text: str) -> Note:
        text = text.strip()
        if not text:
            raise ValueError("A note needs text.")
        note = Note(id=self._next_id(self.notes), text=text)
        self.notes.append(note)
        self.save()
        return note

    def search_notes(self, query: str) -> list[Note]:
        needle = query.strip().lower()
        if not needle:
            return list(self.notes)
        return [note for note in self.notes if needle in note.text.lower()]

    def add_reminder(self, text: str, when: str) -> Reminder:
        text = text.strip()
        when = when.strip()
        if not text or not when:
            raise ValueError("A reminder needs text and a time.")
        reminder = Reminder(id=self._next_id(self.reminders), text=text, when=when)
        self.reminders.append(reminder)
        self.save()
        return reminder
