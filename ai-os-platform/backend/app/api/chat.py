"""Chat API — conversation endpoints."""

import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.orchestration.orchestrator import Orchestrator
from app.memory.working import WorkingMemory
from app.memory.semantic import SemanticMemory
from app.models.database import get_conn, save, gen_id, now

router = APIRouter()

orchestrator = Orchestrator()
working_memory = WorkingMemory()
semantic_memory = SemanticMemory()

class ChatMessage(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    user_id: str = "default"
    agent_mode: str = "executive"
    model: Optional[str] = None

@router.post("/chat")
async def chat(msg: ChatMessage):
    """Send a message and get a response."""
    # Validate input
    if not msg.message or len(msg.message.strip()) == 0:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    # Get or create conversation
    conversation_id = msg.conversation_id or working_memory.get_conversation_id(msg.user_id, msg.message[:50])

    # Save user message to working memory
    working_memory.add_message(conversation_id, "user", msg.message)

    # Get context
    context = working_memory.get_context(conversation_id)

    # Execute via orchestrator
    result = orchestrator.execute(
        goal=msg.message,
        agent_mode=msg.agent_mode,
        conversation_id=conversation_id,
        user_id=msg.user_id
    )

    # Save assistant response
    working_memory.add_message(conversation_id, "assistant", result.response)

    # Update conversation
    working_memory.update_conversation(conversation_id, msg.message[:50])

    # Store episodic memory
    from app.memory.episodic import EpisodicMemory
    episodic = EpisodicMemory()
    episodic.store_experience(msg.user_id, conversation_id,
                              summary=f"User asked: {msg.message[:100]}",
                              task_result=result.response[:200])

    return {
        "response": result.response,
        "conversation_id": conversation_id,
        "agents_used": result.agents_used,
        "tools_used": result.tools_used,
        "steps": result.steps,
        "status": result.status,
        "duration_ms": result.duration_ms,
        "timestamp": result.timestamp
    }

@router.get("/chat/history")
async def chat_history(conversation_id: str):
    """Get conversation history."""
    context = working_memory.get_context(conversation_id, limit=100)
    return {"conversation_id": conversation_id, "messages": context}

@router.get("/chat/conversations")
async def list_conversations(user_id: str = "default"):
    """List all conversations for a user."""
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, title, model_name, agent_mode, created_at, updated_at "
        "FROM conversations WHERE user_id=? ORDER BY updated_at DESC LIMIT 20",
        (user_id,)
    ).fetchall()
    conn.close()
    return {"conversations": [dict(r) for r in rows]}

@router.post("/chat/search")
async def search_conversations(query: str, user_id: str = "default"):
    """Search conversation history."""
    conn = get_conn()
    rows = conn.execute(
        "SELECT m.content, m.role, m.created_at, c.title "
        "FROM messages m JOIN conversations c ON m.conversation_id = c.id "
        "WHERE c.user_id=? AND m.content LIKE ? ORDER BY m.created_at DESC LIMIT 20",
        (user_id, f"%{query}%")
    ).fetchall()
    conn.close()
    return {"results": [dict(r) for r in rows], "query": query}
