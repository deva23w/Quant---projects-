"""Agents API — agent management and execution endpoints."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.orchestration.orchestrator import Orchestrator
from app.ai_engine.reasoning import ReasoningEngine

router = APIRouter()
orchestrator = Orchestrator()
reasoning = ReasoningEngine()

class AgentExecuteRequest(BaseModel):
    goal: str
    agent_name: Optional[str] = None
    agent_mode: str = "executive"
    conversation_id: str = ""
    user_id: str = "default"

@router.get("/agents")
async def list_agents():
    """List all available agents."""
    return {"agents": orchestrator.get_all_agents()}

@router.get("/agents/{agent_name}")
async def get_agent(agent_name: str):
    """Get agent details."""
    agent = orchestrator.get_agent(agent_name)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")
    return agent.get_metadata()

@router.post("/agent/execute")
async def execute_agent(req: AgentExecuteRequest):
    """Execute a task using the orchestrator."""
    if not req.goal or len(req.goal.strip()) == 0:
        raise HTTPException(status_code=400, detail="Goal is required")

    result = orchestrator.execute(
        goal=req.goal,
        agent_mode=req.agent_mode,
        conversation_id=req.conversation_id,
        user_id=req.user_id
    )

    return {
        "task_id": gen_id() if (gen_id := __import__("uuid").uuid4) else "",
        "goal": result.goal,
        "status": result.status,
        "response": result.response,
        "agents_used": result.agents_used,
        "tools_used": result.tools_used,
        "steps": result.steps,
        "errors": result.errors,
        "duration_ms": result.duration_ms,
        "timestamp": result.timestamp
    }

@router.get("/agent/plan")
async def plan_task(goal: str):
    """Create a reasoning plan for a goal."""
    chain = reasoning.decompose_goal(goal)
    complexity = reasoning.assess_complexity(goal)
    return {
        "goal": goal,
        "complexity": complexity,
        "steps": [
            {"step": s.step, "action": s.action, "description": s.description, "tool": s.tool}
            for s in chain.steps
        ]
    }

@router.get("/agent/tasks")
async def list_tasks(user_id: str = "default"):
    """List all tasks."""
    from app.models.database import get_conn
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, agent_name, goal, status, created_at, completed_at "
        "FROM tasks ORDER BY created_at DESC LIMIT 50"
    ).fetchall()
    conn.close()
    return {"tasks": [dict(r) for r in rows]}

@router.get("/agent/task/{task_id}")
async def get_task(task_id: str):
    """Get a specific task detail."""
    from app.models.database import get_conn
    import json
    conn = get_conn()
    row = conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Task not found")

    task = dict(row)
    task["plan"] = json.loads(task["plan"]) if task["plan"] else []
    task["result"] = json.loads(task["result"]) if task["result"] else {}
    return task
