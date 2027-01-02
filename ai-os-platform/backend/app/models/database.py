"""Database layer — SQLite schema with pgvector-compatible design.

Uses SQLite by default for zero-dependency deployment.
Designed to be portable to PostgreSQL + pgvector for production.
"""

import sqlite3
import os
import json
import uuid
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "ai_os.db")

SCHEMA = """
-- Users
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    display_name TEXT,
    preferences TEXT,
    created_at TEXT NOT NULL
);

-- Sessions
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    token_hash TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- Conversations
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT,
    model_provider TEXT DEFAULT 'local',
    model_name TEXT DEFAULT 'local',
    agent_mode TEXT DEFAULT 'executive',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Messages
CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    metadata TEXT,
    token_count INTEGER DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id);

-- Working Memory
CREATE TABLE IF NOT EXISTS working_memory (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    context TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT
);

-- Episodic Memory
CREATE TABLE IF NOT EXISTS episodic_memory (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    conversation_id TEXT,
    summary TEXT,
    task_result TEXT,
    created_at TEXT NOT NULL
);

-- Semantic Memory (embeddings stored as JSON in SQLite; pgvector in Postgres)
CREATE TABLE IF NOT EXISTS semantic_memory (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    content TEXT NOT NULL,
    embedding TEXT NOT NULL,
    metadata TEXT,
    created_at TEXT NOT NULL
);

-- Tasks
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    conversation_id TEXT,
    agent_name TEXT NOT NULL,
    goal TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    plan TEXT,
    result TEXT,
    parent_task_id TEXT,
    created_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);

-- Agent Messages (inter-agent communication)
CREATE TABLE IF NOT EXISTS agent_messages (
    id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    from_agent TEXT NOT NULL,
    to_agent TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- Tool Execution Logs
CREATE TABLE IF NOT EXISTS tool_execution_logs (
    id TEXT PRIMARY KEY,
    tool_name TEXT NOT NULL,
    input TEXT,
    output TEXT,
    status TEXT NOT NULL,
    error TEXT,
    execution_time_ms INTEGER DEFAULT 0,
    user_id TEXT,
    created_at TEXT NOT NULL
);

-- Evaluations
CREATE TABLE IF NOT EXISTS evaluations (
    id TEXT PRIMARY KEY,
    conversation_id TEXT,
    response_id TEXT,
    quality_score REAL DEFAULT 0,
    hallucination_flag INTEGER DEFAULT 0,
    factual_check TEXT,
    user_feedback INTEGER,
    model_compare TEXT,
    created_at TEXT NOT NULL
);

-- Audit Logs
CREATE TABLE IF NOT EXISTS audit_logs (
    id TEXT PRIMARY KEY,
    user_id TEXT,
    action TEXT NOT NULL,
    resource TEXT,
    details TEXT,
    ip TEXT,
    created_at TEXT NOT NULL
);

-- User Settings
CREATE TABLE IF NOT EXISTS user_settings (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    theme TEXT DEFAULT 'system',
    default_model TEXT DEFAULT 'local',
    default_agent_mode TEXT DEFAULT 'executive',
    preferences TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""

def get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()

def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def gen_id():
    return str(uuid.uuid4())[:12]

# --- Generic helpers ---

def save(conn, table, data):
    """Insert a record into a table."""
    cols = list(data.keys())
    vals = list(data.values())
    placeholders = ",".join("?" * len(cols))
    col_str = ",".join(cols)
    cursor = conn.execute(f"INSERT INTO {table} ({col_str}) VALUES ({placeholders})", vals)
    conn.commit()
    return cursor.lastrowid if cursor.lastrowid else data.get("id")

def query_all(conn, table, where="", params=()):
    """Query all records from a table."""
    sql = f"SELECT * FROM {table}"
    if where:
        sql += f" WHERE {where}"
    return conn.execute(sql, params).fetchall()

def query_one(conn, table, where, params=()):
    """Query a single record."""
    rows = query_all(conn, table, where, params)
    return rows[0] if rows else None

def update(conn, table, set_data, where, params=()):
    """Update records in a table."""
    set_str = ",".join(f"{k}=?" for k in set_data)
    vals = list(set_data.values()) + list(params)
    conn.execute(f"UPDATE {table} SET {set_str} WHERE {where}", vals)
    conn.commit()
