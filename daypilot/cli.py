"""Command line entry point for DayPilot.

Author: Aryanmouli Cherupalli
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from .agent import DayPilot

DEMO_COMMANDS = [
    "add task write the project report for 90 minutes high priority",
    "add task review pull requests for 45 minutes medium priority",
    "add task book a dentist appointment for 15 minutes low priority",
    "remind me to call Sam at 6 pm",
    "note: the client call moved to Friday",
    "plan my day from 9 am to 5 pm",
    "calculate 12 * 8 + 5",
    "brief me",
]

DEFAULT_STORE = Path.home() / ".daypilot" / "daypilot.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="daypilot",
        description="DayPilot: a personal assistant agent that plans your day.",
    )
    parser.add_argument("command", nargs="*", help="One plain language command to run.")
    parser.add_argument("--store", default=str(DEFAULT_STORE), help="Path to the local JSON store.")
    parser.add_argument("--demo", action="store_true", help="Run a scripted demo session.")
    parser.add_argument("--quiet", action="store_true", help="Hide the agent steps, show the report only.")
    return parser


def run_demo() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        agent = DayPilot(Path(tmp) / "demo.json")
        print(f"DayPilot demo session. {agent.mode_label}")
        for command in DEMO_COMMANDS:
            print(f"\nYou: {command}")
            print(agent.handle(command).render(show_steps=True))
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.demo:
        return run_demo()
    agent = DayPilot(args.store)
    if args.command:
        print(agent.handle(" ".join(args.command)).render(show_steps=not args.quiet))
        return 0
    print(f"DayPilot is listening. {agent.mode_label}")
    print("Type a command, 'help' for examples, or 'quit' to stop.")
    while True:
        try:
            line = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if line.lower() in {"quit", "exit"}:
            return 0
        if line:
            print(agent.handle(line).render(show_steps=not args.quiet))
    return 0


if __name__ == "__main__":
    sys.exit(main())
