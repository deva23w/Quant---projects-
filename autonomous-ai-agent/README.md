# Autonomous AI Agent

A production-grade **autonomous AI agent** with task planning, tool execution, multi-step reasoning, and a real-time control panel UI.

## What It Does

A complete autonomous agent that:
- **Decomposes goals** into actionable execution plans
- **Executes tools** — calculator, text analysis, data sorting, JSON formatting, date lookup, pattern matching, summarization, statistics
- **Runs a reasoning loop** — plan → execute → observe → complete
- **Manages task lifecycle** — pending → running → completed, with step-by-step tracking
- **Persists tasks** — all tasks and results saved to SQLite
- **Control panel UI** — submit goals, view execution plans, watch step-by-step results, browse task history

## Architecture

```
autonomous-ai-agent/
├── backend/
│   ├── app.py                  # Flask application factory
│   ├── agent/
│   │   ├── core.py             # Core engine: planning, execution, reasoning loop
│   │   └── tools/
│   │       └── registry.py     # Tool registry: registration & execution
│   ├── models/
│   │   └── database.py         # SQLite: tasks table with persistence
│   └── routes/
│       └── agent.py            # REST API: /task, /status, /tools, /tasks
├── frontend/
│   ├── templates/
│   │   └── index.html          # Control panel UI
│   └── static/
│       ├── style.css           # Panel styling
│       └── app.js              # Task execution, rendering, history
├── tests/
└── README.md
```

## Tech Stack
- **Backend:** Python 3.10+, Flask, SQLite (WAL mode), Flask-CORS
- **Frontend:** HTML5, CSS3, vanilla JavaScript

## Quick Start

```bash
cd autonomous-ai-agent/backend
pip install flask flask-cors
python app.py
```

Open http://localhost:5001

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/agent/task` | Submit a goal, agent plans and executes |
| GET | `/api/agent/status` | Agent status + available tools |
| GET | `/api/agent/tasks` | List all tasks |
| GET | `/api/agent/task/<id>` | Get task detail with steps |
| GET | `/api/agent/tools` | List all available tools |
| POST | `/api/agent/tools/execute` | Execute a specific tool directly |

## Available Tools (8)

| Tool | Description |
|------|-------------|
| **calculator** | Math expression evaluation |
| **word_count** | Word/character/sentence counting |
| **json_format** | JSON formatting & validation |
| **text_stats** | Text analysis: frequency, avg length, reading time |
| **data_sort** | Sort numbers or strings |
| **date_info** | Current date, time, day information |
| **pattern_match** | Regex pattern matching in text |
| **summarize** | Text summarization via key sentence extraction |

## How It Works

### Task Planning
1. User submits a goal (e.g., "Calculate 25 * 18 + 7")
2. Agent analyzes the goal using word-boundary keyword matching
3. Decomposes into an execution plan (1+ steps, each mapped to a tool)
4. Executes each step in sequence, capturing results

### Reasoning Loop
```
Goal → Plan (what tools to use) → Execute Step 1 → Observe → Execute Step 2 → ... → Complete
```

### Example Tasks

| Goal | Tool Used | Result |
|------|-----------|--------|
| "Calculate 25 * 18 + 7" | calculator | 457 |
| "Sort: 42, 17, 88, 3, 56, 21" | data_sort | [3, 17, 21, 42, 56, 88] |
| "Count the words in: ..." | word_count | word count, chars, sentences |
| "Analyze statistics for: ..." | text_stats | frequency, avg length, reading time |
| "Summarize: ..." | summarize | key sentences extracted |
| "Get current date and time" | date_info | date, time, day, month |

## Example API Call

```bash
curl -X POST http://localhost:5001/api/agent/task \
  -H "Content-Type: application/json" \
  -d '{"goal": "Calculate 25 * 18 + 7"}'
```

Response includes the full plan, step-by-step execution, and results.
