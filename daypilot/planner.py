"""Day planning: turn open tasks into a realistic time blocked schedule.

Author: Aryanmouli Cherupalli
"""

from __future__ import annotations

from dataclasses import dataclass

from .store import Task

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


@dataclass(frozen=True)
class Block:
    start_minute: int
    end_minute: int
    label: str
    kind: str  # "task" or "break"


@dataclass(frozen=True)
class DayPlan:
    blocks: list[Block]
    overflow: list[Task]
    focus_minutes: int
    free_minutes: int

    def render(self) -> str:
        if not self.blocks:
            lines = ["Your day is clear. No open tasks to schedule."]
        else:
            lines = ["Here is your plan:"]
            for block in self.blocks:
                lines.append(
                    f"  {format_clock(block.start_minute)} to {format_clock(block.end_minute)}"
                    f"  {block.label}"
                )
        lines.append(
            f"Focus time planned: {self.focus_minutes} minutes. "
            f"Free time left: {self.free_minutes} minutes."
        )
        if self.overflow:
            names = ", ".join(task.title for task in self.overflow)
            lines.append(f"Did not fit today: {names}.")
        return "\n".join(lines)


def format_clock(minute_of_day: int) -> str:
    hour, minute = divmod(minute_of_day % (24 * 60), 60)
    suffix = "AM" if hour < 12 else "PM"
    display_hour = hour % 12 or 12
    return f"{display_hour}:{minute:02d} {suffix}"


def parse_clock(text: str) -> int:
    """Parse '9', '9 am', '5:30 pm' or '17:00' into minutes after midnight."""
    cleaned = text.strip().lower().replace(".", "")
    suffix = ""
    for marker in ("am", "pm"):
        if cleaned.endswith(marker):
            suffix = marker
            cleaned = cleaned[: -len(marker)].strip()
            break
    if ":" in cleaned:
        hour_text, minute_text = cleaned.split(":", 1)
        hour, minute = int(hour_text), int(minute_text)
    else:
        hour, minute = int(cleaned), 0
    if not (0 <= minute < 60):
        raise ValueError(f"Cannot read the time {text!r}.")
    if suffix == "pm" and hour < 12:
        hour += 12
    elif suffix == "am" and hour == 12:
        hour = 0
    if not (0 <= hour < 24):
        raise ValueError(f"Cannot read the time {text!r}.")
    return hour * 60 + minute


def plan_day(
    tasks: list[Task],
    start_minute: int = 9 * 60,
    end_minute: int = 17 * 60,
    break_minutes: int = 10,
    break_after_minutes: int = 90,
) -> DayPlan:
    """Schedule open tasks by priority, with a short break after long focus."""
    if end_minute <= start_minute:
        raise ValueError("The day must end after it starts.")
    ordered = sorted(
        (task for task in tasks if not task.done),
        key=lambda task: (PRIORITY_ORDER.get(task.priority, 1), task.minutes, task.id),
    )
    blocks: list[Block] = []
    overflow: list[Task] = []
    cursor = start_minute
    focus_since_break = 0
    focus_total = 0
    for task in ordered:
        if focus_since_break >= break_after_minutes and cursor + break_minutes < end_minute:
            blocks.append(Block(cursor, cursor + break_minutes, "Break", "break"))
            cursor += break_minutes
            focus_since_break = 0
        if cursor + task.minutes > end_minute:
            overflow.append(task)
            continue
        blocks.append(Block(cursor, cursor + task.minutes, task.title, "task"))
        cursor += task.minutes
        focus_since_break += task.minutes
        focus_total += task.minutes
    free = max(0, end_minute - cursor)
    return DayPlan(blocks=blocks, overflow=overflow, focus_minutes=focus_total, free_minutes=free)
