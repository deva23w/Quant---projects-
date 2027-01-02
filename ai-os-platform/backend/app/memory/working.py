"""Working Memory — current conversation, task state, and temporary context."""

import json
from datetime import datetime
from app.models.database import get_conn, save, query_one, query_all, gen_id, now

class WorkingMemory:
    """Manages the active conversation context and task state."""

    def __init__(self, max_messages: int = 20):
        self.max_messages = max_messages

    def add_message(self, conversation_id: str, role: str, content: str, metadata: dict = None) -> str:
        """Add a message to the working memory."""
        msg_id = gen_id()
        conn = get_conn()
        save(conn, "messages", {
            "id": msg_id,
            "conversation_id": conversation_id,
            "role": role,
            "content": content,
            "metadata": json.dumps(metadata) if metadata else "",
            "token_count": len(content) // 4,  # Approximate token count
            "created_at": now()
        })
        conn.close()
        return msg_id

    def get_context(self, conversation_id: str, limit: int = None) -> list:
        """Get the working memory context for a conversation."""
        limit = limit or self.max_messages
        conn = get_conn()
        rows = conn.execute(
            "SELECT role, content, created_at FROM messages "
            "WHERE conversation_id=? ORDER BY created_at ASC LIMIT ?",
            (conversation_id, limit)
        ).fetchall()
        conn.close()
        return [{"role": r["role"], "content": r["content"], "time": r["created_at"]} for r in rows]

    def get_last_user_message(self, conversation_id: str) -> str:
        """Get the last user message."""
        conn = get_conn()
        row = conn.execute(
            "SELECT content FROM messages WHERE conversation_id=? AND role='user' "
            "ORDER BY created_at DESC LIMIT 1",
            (conversation_id,)
        ).fetchone()
        conn.close()
        return row["content"] if row else ""

    def get_conversation_id(self, user_id: str, title: str = None) -> str:
        """Get or create a conversation for a user."""
        conn = get_conn()
        # Find most recent conversation
        row = conn.execute(
            "SELECT id FROM conversations WHERE user_id=? ORDER BY updated_at DESC LIMIT 1",
            (user_id,)
        ).fetchone()

        if row:
            return row["id"]

        conv_id = gen_id()
        save(conn, "conversations", {
            "id": conv_id,
            "user_id": user_id,
            "title": title or "New Conversation",
            "created_at": now(),
            "updated_at": now()
        })
        conn.close()
        return conv_id

    def update_conversation(self, conversation_id: str, title: str = None):
        """Update conversation metadata."""
        conn = get_conn()
        from app.models.database import update
        update_data = {"updated_at": now()}
        if title:
            update_data["title"] = title
        update(conn, "conversations", update_data, "id=?", (conversation_id,))
        conn.close()

    def compress_context(self, conversation_id: str) -> str:
        """Compress the working memory into a summary."""
        context = self.get_context(conversation_id)
        if len(context) <= 10:
            return "Recent conversation with minimal context."

        # Take last few messages and summarize
        recent = context[-5:]
        summary = "Recent conversation:\n"
        for msg in recent:
            role_prefix = "User" if msg["role"] == "user" else "Assistant"
            summary += f"{role_prefix}: {msg['content'][:100]}\n"

        return summary

    def clear_context(self, conversation_id: str):
        """Clear all messages from working memory."""
        conn = get_conn()
        from app.models.database import update
        update(conn, "messages", {}, "conversation_id=?", (conversation_id,))
        # Actually delete
        conn.execute("DELETE FROM messages WHERE conversation_id=?", (conversation_id,))
        conn.commit()
        conn.close()
