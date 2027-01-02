"""Audit logging — records all sensitive actions and tool executions."""

import json
from app.models.database import get_conn, save, gen_id, now

def log_action(user_id: str = None, action: str = "", resource: str = "",
               details: dict = None, ip: str = "") -> str:
    """Log an audit entry."""
    log_id = gen_id()
    conn = get_conn()
    save(conn, "audit_logs", {
        "id": log_id,
        "user_id": user_id or "",
        "action": action,
        "resource": resource,
        "details": json.dumps(details) if details else "",
        "ip": ip or "",
        "created_at": now()
    })
    conn.close()
    return log_id

def get_logs(user_id: str = None, limit: int = 100) -> list:
    """Get audit logs, optionally filtered by user."""
    conn = get_conn()
    if user_id:
        rows = conn.execute(
            "SELECT * FROM audit_logs WHERE user_id=? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?",
            (limit,)
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
