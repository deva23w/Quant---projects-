"""Memory API — memory management and search endpoints."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.memory.semantic import SemanticMemory
from app.memory.episodic import EpisodicMemory
from app.memory.working import WorkingMemory

router = APIRouter()
semantic_memory = SemanticMemory()
episodic_memory = EpisodicMemory()
working_memory = WorkingMemory()

class MemoryStoreRequest(BaseModel):
    content: str
    user_id: str = "default"
    metadata: Optional[dict] = None

class MemorySearchRequest(BaseModel):
    query: str
    user_id: str = "default"
    top_k: int = 5

@router.post("/memory/store")
async def store_memory(req: MemoryStoreRequest):
    """Store knowledge in semantic memory."""
    mem_id = semantic_memory.store(req.user_id, req.content, req.metadata)
    return {"id": mem_id, "status": "stored"}

@router.post("/memory/search")
async def search_memory(req: MemorySearchRequest):
    """Search semantic memory."""
    results = semantic_memory.search_by_user(req.user_id, req.query, req.top_k)
    return {"query": req.query, "results": results}

@router.get("/memory/all")
async def get_all_memory(user_id: str = "default", limit: int = 100):
    """Get all semantic memory entries."""
    return {"entries": semantic_memory.get_all(user_id, limit), "count": semantic_memory.count(user_id)}

@router.delete("/memory/{memory_id}")
async def delete_memory(memory_id: str):
    """Delete a memory entry."""
    success = semantic_memory.delete(memory_id)
    if not success:
        raise HTTPException(status_code=404, detail="Memory entry not found")
    return {"status": "deleted", "id": memory_id}

@router.get("/memory/episodic")
async def get_episodic(user_id: str = "default", limit: int = 10):
    """Get episodic memories."""
    return {"memories": episodic_memory.get_recent_experiences(user_id, limit)}

@router.post("/memory/episodic/search")
async def search_episodic(req: MemorySearchRequest):
    """Search episodic memories."""
    results = episodic_memory.search(req.user_id, req.query, req.top_k)
    return {"query": req.query, "results": results}

@router.get("/memory/stats")
async def memory_stats(user_id: str = "default"):
    """Get memory statistics."""
    return {
        "semantic_count": semantic_memory.count(user_id),
        "episodic_count": episodic_memory.count(user_id),
        "embedding_dimensions": semantic_memory.embedder.dimensions
    }
