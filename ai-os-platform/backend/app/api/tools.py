"""Tools API — tool registry and execution endpoints."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.tools.registry import ToolRegistry
from app.core.security import InputValidator
from app.core.audit import log_action

router = APIRouter()
tool_registry = ToolRegistry()

class ToolExecuteRequest(BaseModel):
    tool: str
    input: Optional[dict] = None
    user_id: str = "default"

@router.get("/tools")
async def list_tools():
    """List all available tools."""
    return {"tools": tool_registry.list_tools()}

@router.get("/tools/{tool_name}")
async def get_tool(tool_name: str):
    """Get tool schema details."""
    schema = tool_registry.get_tool(tool_name)
    if not schema:
        raise HTTPException(status_code=404, detail=f"Tool '{tool_name}' not found")
    return {
        "name": schema.name,
        "description": schema.description,
        "input_schema": schema.input_schema,
        "output_schema": schema.output_schema,
        "permission_level": schema.permission_level,
        "requires_approval": schema.requires_approval,
        "timeout_ms": schema.timeout_ms,
        "enabled": schema.enabled
    }

@router.post("/tools/execute")
async def execute_tool(req: ToolExecuteRequest):
    """Execute a tool."""
    valid, error = InputValidator.validate_tool_input(req.tool, req.input or {})
    if not valid:
        raise HTTPException(status_code=400, detail=error)

    # Check if tool exists
    if not tool_registry.has_tool(req.tool):
        raise HTTPException(status_code=404, detail=f"Tool '{req.tool}' not found or disabled")

    # Log the action
    log_action(user_id=req.user_id, action=f"tool_execute:{req.tool}", resource=req.tool)

    # Execute
    input_data = req.input or {}
    if isinstance(input_data, dict):
        result = tool_registry.execute(req.tool, input_data)
    else:
        result = tool_registry.execute(req.tool, input_data)

    return {"tool": req.tool, "result": result}

@router.get("/tools/logs")
async def tool_logs(limit: int = 50):
    """Get tool execution logs."""
    from app.models.database import get_conn
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM tool_execution_logs ORDER BY created_at DESC LIMIT ?",
        (limit,)
    ).fetchall()
    conn.close()
    return {"logs": [dict(r) for r in rows]}
