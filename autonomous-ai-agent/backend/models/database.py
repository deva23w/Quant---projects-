"""Database for AI Agent task persistence."""

import sqlite3
import os
import json
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "agent.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    goal TEXT NOT NULL,
    status TEXT NOT NULL,
    plan TEXT,
    result TEXT,
    created_at TEXT NOT NULL,
    completed_at TEXT
);
"""

def get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    return conn

def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()

def save_task(task):
    conn = get_conn()
    conn.execute(
        "INSERT OR REPLACE INTO tasks (id, goal, status, plan, result, created_at, completed_at) VALUES (?,?,?,?,?,?,?)",
        (task["id"], task["goal"], task["status"],
         json.dumps(task.get("plan", [])),
         json.dumps(task.get("steps", [])),
         task["created_at"], task.get("completed_at"))
    )
    conn.commit()
    conn.close()

def get_task(task_id):
    conn = get_conn()
    row = conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    conn.close()
    if row:
        return {
            "id": row["id"], "goal": row["goal"], "status": row["status"],
            "plan": json.loads(row["plan"]) if row["plan"] else [],
            "steps": json.loads(row["result"]) if row["result"] else [],
            "created_at": row["created_at"], "completed_at": row["completed_at"]
        }
    return None

def list_tasks():
    conn = get_conn()
    rows = conn.execute("SELECT id, goal, status, created_at FROM tasks ORDER BY created_at DESC").fetchall()
    conn.close()
    return [{"id": r["id"], "goal": r["goal"], "status": r["status"], "created_at": r["created_at"]} for r in rows]
