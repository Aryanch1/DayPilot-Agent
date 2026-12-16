# DayPilot Agent

A Jarvis style personal assistant agent that understands plain language commands, plans the steps, uses its tools, and reports back. Tell it your tasks in normal words and it builds a realistic plan for your day, with priorities first, breaks after long focus, and an honest list of what did not fit.

Built by Aryanmouli Cherupalli.

## Who it helps

Anyone who starts the day with a pile of tasks and no plan. Students, developers, founders and busy professionals can hand DayPilot the pile and get back a time blocked schedule plus a short morning briefing.

## What it does

- Understands plain language: add tasks with duration and priority, save notes, set reminders, search notes, complete tasks, calculate, ask for a briefing, or ask for a day plan.
- Runs a clear agent loop for every command: understand the request, plan the tool call, use the tool, report back. The steps are printed so you can see exactly what it did.
- Plans the day by priority, inserts a break after 90 minutes of focus, reports focus time and free time, and names any task that did not fit instead of silently dropping it.
- Chains commands: `add task ship the release for 60 minutes and then plan my day`.
- Stores everything locally in one JSON file with atomic writes. No account, no server.
- Calculates safely: arithmetic only, code and function calls are rejected.

## How it works

DayPilot is pure Python standard library. A small brain maps each command to one validated tool call. By default it runs in a clearly labelled demo mode with a local rule based brain, so it works fully offline with no model key and nothing leaves your machine.

If you set `GEMINI_API_KEY` in your environment, Google Gemini classifies commands into the same intent shape instead. That is the recommended way to use DayPilot. The key is read from the environment only, never stored in code or on disk, every tool name the model returns is validated against an allowlist before anything runs, and any model failure falls back to the local brain. Optional settings: `DAYPILOT_AI_BASE_URL` and `DAYPILOT_AI_MODEL`.

## Run it on your desktop

You need Python 3.10 or newer. Nothing else to install, DayPilot uses only the Python standard library.

Step 1, download the code:

```bash
git clone https://github.com/Aryanch1/DayPilot-Agent.git
cd DayPilot-Agent
```

No git? On the GitHub page press Code, then Download ZIP, unzip it, and open a terminal inside that folder.

Step 2, try the demo. It works fully offline, no key, no account:

Windows PowerShell or Command Prompt:

```powershell
python -m daypilot --demo
```

Mac or Linux:

```bash
python3 -m daypilot --demo
```

Step 3, use it for real, one command or a full chat session:

```bash
python -m daypilot "add task write the report for 45 minutes high priority"
python -m daypilot "plan my day from 9 am to 5 pm"
python -m daypilot
```

On Mac or Linux use `python3` instead of `python`. The last form opens an interactive session where you type plain language commands. Your data lives at `~/.daypilot/daypilot.json` unless you pass `--store path`. Add `--quiet` to hide the agent steps.

## Use it online with Gemini, recommended

By default DayPilot runs offline with its local brain. Better: give it a Gemini API key so Google Gemini understands your commands. Get a free key from Google AI Studio at https://aistudio.google.com/apikey then set it as an environment variable. The key stays on your machine, it is never stored in code or on disk, and if the model ever fails DayPilot falls back to the local brain automatically.

Windows PowerShell:

```powershell
$env:GEMINI_API_KEY = "your key here"
python -m daypilot
```

Mac or Linux:

```bash
export GEMINI_API_KEY="your key here"
python3 -m daypilot
```

The default model is `gemini-3.5-flash-lite`. Optional settings: `DAYPILOT_AI_MODEL` picks another Gemini model, and `DAYPILOT_AI_BASE_URL` points at any other OpenAI compatible chat endpoint if you prefer a different provider. Never paste your real key into code, a README, or a commit. Environment variable only. Every tool the model asks for is checked against an allowlist before anything runs, so the model can never run code on your machine.

## Example session

Real output from a local run of `python3 -m daypilot --demo` (full session in `examples/demo_session.txt`):

```text
DayPilot demo session. Demo mode: local brain, no model key set, nothing leaves this machine.

You: add task write the project report for 90 minutes high priority
  Understood: You want a 90 minute high priority task added.
  Plan: call add_task with {'title': 'write the project report', 'minutes': 90, 'priority': 'high'}.
  Tool add_task finished.
Added task 1: write the project report (90 minutes, high priority).

You: plan my day from 9 am to 5 pm
  Understood: You want a plan from 9 am to 5 pm.
  Plan: call plan_my_day with {'start': '9 am', 'end': '5 pm'}.
  Tool plan_my_day finished.
Here is your plan:
  9:00 AM to 10:30 AM  write the project report
  10:30 AM to 10:40 AM  Break
  10:40 AM to 11:25 AM  review pull requests
  11:25 AM to 11:40 AM  book a dentist appointment
Focus time planned: 150 minutes. Free time left: 320 minutes.

You: calculate 12 * 8 + 5
  Understood: You want a calculation.
  Plan: call calculate with {'expression': '12 * 8 + 5'}.
  Tool calculate finished.
12 * 8 + 5 = 101
```

## Commands it understands

```text
add task write the report for 45 minutes high priority
plan my day from 9 am to 5 pm
remind me to call Sam at 6 pm
note: the client call moved to Friday
search notes for client
list tasks
complete task 1
calculate 12 * 8 + 5
brief me
help
```

## Tests

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q
```

26 tests cover command understanding, the agent loop, day planning with breaks and overflow, the local store, safe calculation, and model tool validation with a fake transport.

## Tech used

Python 3.10 or newer, standard library only at runtime. pytest is the only development dependency and it is pinned in `requirements.txt`.

## License

MIT License. Copyright (c) 2026 Aryanmouli Cherupalli
