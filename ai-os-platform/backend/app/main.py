"""AI OS Platform — Main FastAPI Application Entry Point."""

import os
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.config import settings
from app.models.database import init_db
from app.core.security import rate_limiter, verify_token
from app.core.audit import log_action

# Initialize database
init_db()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Production-grade AI OS Platform with autonomous multi-agent architecture",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting middleware
@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    allowed, retry = rate_limiter.check(client_ip)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. Try again in {retry} seconds."
        )
    return await call_next(request)

# Include API routers
from app.api.chat import router as chat_router
from app.api.agents import router as agents_router
from app.api.tools import router as tools_router
from app.api.memory import router as memory_router
from app.api.settings import router as settings_router

app.include_router(chat_router, prefix="/api")
app.include_router(agents_router, prefix="/api")
app.include_router(tools_router, prefix="/api")
app.include_router(memory_router, prefix="/api")
app.include_router(settings_router, prefix="/api")

@app.get("/api/health")
async def health():
    return {"status": "healthy", "version": settings.app_version, "service": settings.app_name}

@app.get("/api/status")
async def status():
    """Full system status."""
    from app.ai_engine.llm_router import LLMRouter
    from app.orchestration.orchestrator import Orchestrator
    from app.tools.registry import ToolRegistry
    from app.memory.semantic import SemanticMemory

    llm_router = LLMRouter()
    orchestrator = Orchestrator()
    tool_registry = ToolRegistry()
    semantic_memory = SemanticMemory()

    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "status": "healthy",
        "llm_providers": llm_router.get_available_providers(),
        "agents_registered": len(orchestrator.get_all_agents()),
        "tools_registered": len(tool_registry.list_tools()),
        "memory_entries": semantic_memory.count(),
        "default_model": settings.default_model,
        "agent_modes": ["executive", "direct", "autonomous"]
    }

# Serve frontend static files
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
if os.path.exists(frontend_dir):
    if os.path.exists(os.path.join(frontend_dir, "index.html")):
        @app.get("/")
        async def index():
            return FileResponse(os.path.join(frontend_dir, "index.html"))

        app.mount("/static", StaticFiles(directory=os.path.join(frontend_dir, "static")), name="static")
    else:
        # Create frontend dir with placeholder
        os.makedirs(os.path.join(frontend_dir, "static"), exist_ok=True)

if __name__ == "__main__":
    import uvicorn
    print("=" * 60)
    print(f"{settings.app_name} v{settings.app_version}")
    print("=" * 60)
    print(f"API:    http://localhost:8000/api")
    print(f"Status: http://localhost:8000/api/status")
    print(f"Health: http://localhost:8000/api/health")
    print("=" * 60)
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=settings.debug)
