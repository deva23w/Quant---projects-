"""Settings API — user settings and preferences."""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

from app.models.database import get_conn, save, query_one, gen_id, now

router = APIRouter()

class SettingsUpdate(BaseModel):
    user_id: str = "default"
    theme: Optional[str] = None
    default_model: Optional[str] = None
    default_agent_mode: Optional[str] = None
    preferences: Optional[dict] = None

@router.get("/settings")
async def get_settings(user_id: str = "default"):
    """Get user settings."""
    conn = get_conn()
    row = query_one(conn, "user_settings", "user_id=?", (user_id,))
    conn.close()

    if row:
        import json
        return {
            "user_id": row["user_id"],
            "theme": row["theme"],
            "default_model": row["default_model"],
            "default_agent_mode": row["default_agent_mode"],
            "preferences": json.loads(row["preferences"]) if row["preferences"] else {}
        }
    else:
        return {
            "user_id": user_id,
            "theme": "system",
            "default_model": "local",
            "default_agent_mode": "executive",
            "preferences": {}
        }

@router.post("/settings")
async def update_settings(req: SettingsUpdate):
    """Update user settings."""
    conn = get_conn()

    existing = query_one(conn, "user_settings", "user_id=?", (req.user_id,))

    if existing:
        import json
        current_prefs = json.loads(existing["preferences"]) if existing["preferences"] else {}
        if req.preferences:
            current_prefs.update(req.preferences)

        conn.execute(
            "UPDATE user_settings SET theme=?, default_model=?, default_agent_mode=?, preferences=?, updated_at=? WHERE user_id=?",
            (req.theme or existing["theme"],
             req.default_model or existing["default_model"],
             req.default_agent_mode or existing["default_agent_mode"],
             json.dumps(current_prefs),
             now(),
             req.user_id)
        )
        conn.commit()
    else:
        save(conn, "user_settings", {
            "id": gen_id(),
            "user_id": req.user_id,
            "theme": req.theme or "system",
            "default_model": req.default_model or "local",
            "default_agent_mode": req.default_agent_mode or "executive",
            "preferences": json.dumps(req.preferences) if req.preferences else "{}",
            "created_at": now(),
            "updated_at": now()
        })

    conn.close()
    return {"status": "updated", "user_id": req.user_id}
