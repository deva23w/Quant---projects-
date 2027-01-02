"""Semantic Memory — persistent knowledge with vector embeddings and RAG retrieval."""

import json
from collections import defaultdict
from app.models.database import get_conn, save, query_one, query_all, gen_id, now
from app.memory.embeddings import EmbeddingEngine

class SemanticMemory:
    """Stores and retrieves semantic knowledge using vector embeddings."""

    def __init__(self):
        self.embedder = EmbeddingEngine()

    def store(self, user_id: str, content: str, metadata: dict = None) -> str:
        """Store knowledge with an embedding."""
        embedding = self.embedder.embed(content)
        mem_id = gen_id()
        conn = get_conn()
        save(conn, "semantic_memory", {
            "id": mem_id,
            "user_id": user_id,
            "content": content,
            "embedding": json.dumps(embedding),
            "metadata": json.dumps(metadata) if metadata else "",
            "created_at": now()
        })
        conn.close()
        return mem_id

    def search(self, query: str, top_k: int = 5, min_score: float = 0.01) -> list:
        """Search semantic memory using vector similarity."""
        query_embedding = self.embedder.embed(query)
        conn = get_conn()
        rows = conn.execute(
            "SELECT id, user_id, content, embedding, metadata, created_at FROM semantic_memory"
        ).fetchall()
        conn.close()

        scored = []
        for row in rows:
            embedding = json.loads(row["embedding"])
            score = self.embedder.cosine_similarity(query_embedding, embedding)
            if score >= min_score:
                scored.append({
                    "id": row["id"],
                    "user_id": row["user_id"],
                    "content": row["content"],
                    "score": round(score, 4),
                    "metadata": json.loads(row["metadata"]) if row["metadata"] else {},
                    "created_at": row["created_at"]
                })

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]

    def search_by_user(self, user_id: str, query: str, top_k: int = 5) -> list:
        """Search semantic memory for a specific user."""
        query_embedding = self.embedder.embed(query)
        conn = get_conn()
        rows = conn.execute(
            "SELECT id, user_id, content, embedding, metadata, created_at FROM semantic_memory WHERE user_id=?",
            (user_id,)
        ).fetchall()
        conn.close()

        scored = []
        for row in rows:
            embedding = json.loads(row["embedding"])
            score = self.embedder.cosine_similarity(query_embedding, embedding)
            scored.append({
                "id": row["id"],
                "content": row["content"],
                "score": round(score, 4)
            })

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]

    def delete(self, memory_id: str) -> bool:
        """Delete a semantic memory entry."""
        conn = get_conn()
        conn.execute("DELETE FROM semantic_memory WHERE id=?", (memory_id,))
        conn.commit()
        conn.close()
        return True

    def count(self, user_id: str = None) -> int:
        """Count semantic memory entries."""
        conn = get_conn()
        if user_id:
            row = conn.execute("SELECT COUNT(*) FROM semantic_memory WHERE user_id=?", (user_id,)).fetchone()
        else:
            row = conn.execute("SELECT COUNT(*) FROM semantic_memory").fetchone()
        conn.close()
        return row[0]

    def get_all(self, user_id: str = None, limit: int = 100) -> list:
        """Get all semantic memory entries."""
        conn = get_conn()
        if user_id:
            rows = conn.execute(
                "SELECT id, content, metadata, created_at FROM semantic_memory WHERE user_id=? ORDER BY created_at DESC LIMIT ?",
                (user_id, limit)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, content, metadata, created_at FROM semantic_memory ORDER BY created_at DESC LIMIT ?",
                (limit,)
            ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def get_conn(self):
        """Get database connection (used by other agents)."""
        return get_conn()

    def check_duplicate(self, content: str, user_id: str, threshold: float = 0.95) -> bool:
        """Check if content is already stored (duplicate detection)."""
        existing = self.search_by_user(user_id, content, top_k=1)
        if existing and existing[0]["score"] >= threshold:
            return True
        return False
