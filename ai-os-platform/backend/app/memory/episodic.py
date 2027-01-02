"""Episodic Memory — past conversations, completed tasks, decisions, experiences."""

import json
from app.models.database import get_conn, save, query_one, query_all, gen_id, now

class EpisodicMemory:
    """Stores and retrieves episodic memories — past experiences and task results."""

    def store_experience(self, user_id: str, conversation_id: str, summary: str,
                         task_result: str = None) -> str:
        """Store a conversation experience."""
        mem_id = gen_id()
        conn = get_conn()
        save(conn, "episodic_memory", {
            "id": mem_id,
            "user_id": user_id,
            "conversation_id": conversation_id,
            "summary": summary,
            "task_result": task_result or "",
            "created_at": now()
        })
        conn.close()
        return mem_id

    def search(self, user_id: str, query: str, limit: int = 5) -> list:
        """Search episodic memory using keyword matching."""
        query_lower = query.lower()
        conn = get_conn()
        rows = conn.execute(
            "SELECT * FROM episodic_memory WHERE user_id=? ORDER BY created_at DESC LIMIT 20",
            (user_id,)
        ).fetchall()
        conn.close()

        # Score by keyword overlap
        scored = []
        for row in rows:
            text = (row["summary"] + " " + row["task_result"]).lower()
            query_words = set(query_lower.split())
            text_words = set(text.split())
            overlap = len(query_words & text_words)
            if overlap > 0:
                scored.append((overlap, dict(row)))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in scored[:limit]]

    def get_recent_experiences(self, user_id: str, limit: int = 10) -> list:
        """Get recent episodic memories."""
        conn = get_conn()
        rows = conn.execute(
            "SELECT * FROM episodic_memory WHERE user_id=? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit)
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def delete(self, memory_id: str) -> bool:
        """Delete an episodic memory entry."""
        conn = get_conn()
        conn.execute("DELETE FROM episodic_memory WHERE id=?", (memory_id,))
        conn.commit()
        conn.close()
        return True

    def count(self, user_id: str = None) -> int:
        """Count episodic memories."""
        conn = get_conn()
        if user_id:
            row = conn.execute("SELECT COUNT(*) FROM episodic_memory WHERE user_id=?", (user_id,)).fetchone()
        else:
            row = conn.execute("SELECT COUNT(*) FROM episodic_memory").fetchone()
        conn.close()
        return row[0]
