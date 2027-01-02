"""Application configuration and settings."""

import os
from pathlib import Path
from dataclasses import dataclass, field

BASE_DIR = Path(__file__).resolve().parent.parent

@dataclass
class Settings:
    # App
    app_name: str = "AI OS Platform"
    app_version: str = "1.0.0"
    debug: bool = True

    # Database
    db_path: str = str(BASE_DIR / "data" / "ai_os.db")
    db_type: str = "sqlite"  # sqlite (default) or postgres

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # LLM Providers
    openai_api_key: str = field(default_factory=lambda: os.environ.get("OPENAI_API_KEY", ""))
    anthropic_api_key: str = field(default_factory=lambda: os.environ.get("ANTHROPIC_API_KEY", ""))
    gemini_api_key: str = field(default_factory=lambda: os.environ.get("GEMINI_API_KEY", ""))

    # Default model
    default_model: str = "local"
    default_embedding_model: str = "local-hash-embedding"

    # Security
    secret_key: str = field(default_factory=lambda: os.environ.get("SECRET_KEY", "ai-os-dev-secret-key-2026"))
    algorithm: str = "HS256"
    token_expire_hours: int = 24

    # Rate limiting
    rate_limit_per_minute: int = 120

    # Tool execution
    default_tool_timeout: int = 30  # seconds
    sandbox_timeout: int = 10  # seconds for code execution

    # Memory
    working_memory_limit: int = 20  # max messages in working memory
    semantic_memory_limit: int = 5000  # max embeddings
    context_window_size: int = 8192

    # Vector dimensions (for local embedding)
    vector_dimensions: int = 384

    # Default agent mode
    default_agent_mode: str = "executive"  # executive, direct, autonomous

settings = Settings()
