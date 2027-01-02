# AI OS Platform

A production-grade **autonomous multi-agent AI platform** with a modular AI operating system — not a chatbot wrapper. Built with a full AI intelligence engine, 10 specialized agents, 16 integrated tools, 3-layer memory system, RAG, and a premium web interface.

## Architecture

```
AI OS Platform
├── AI Intelligence Engine
│   ├── LLM Router (OpenAI, Anthropic, Gemini, Local)
│   ├── Adaptive Prompt Manager
│   ├── Multi-step Reasoning Engine
│   └── Structured Response Builder
├── 10 Specialized Agents
│   ├── Executive — coordinates all agents, delivers results
│   ├── Planning — breaks objectives into subtasks
│   ├── Research — researches, verifies, synthesizes
│   ├── Coding — writes, reviews, debugs code
│   ├── Data Analyst — analyzes data, calculations, reports
│   ├── Browser — navigates websites, retrieves info
│   ├── Memory — manages context and knowledge retrieval
│   ├── QA — tests outputs, detects errors, validates
│   ├── Security — audits permissions, code, tools, risks
│   └── Creative — generates ideas, content, solutions
├── 16 Integrated Tools
│   ├── calculator · python_exec · file_read · file_write
│   ├── doc_processor · web_search · db_query · github_api
│   ├── api_call · word_count · text_stats · data_sort
│   ├── json_format · summarize · pattern_match · date_info
├── 3-Layer Memory System
│   ├── Working Memory — current conversation context
│   ├── Episodic Memory — past conversations and tasks
│   └── Semantic Memory — vector embeddings with RAG retrieval
├── Orchestration Engine
│   ├── Sequential, parallel, hierarchical execution
│   ├── Executive, Direct, Autonomous modes
│   └── Task decomposition and result consolidation
├── Security
│   ├── Input validation · prompt injection defense
│   ├── SSRF protection · sandboxed code execution
│   ├── Permission-controlled tools · audit logging
│   └── Rate limiting
└── Premium Web UI
    ├── Chat interface with streaming
    ├── Agent workspace with capabilities
    ├── Tool registry and testing
    ├── Memory management and search
    ├── Task history
    └── Dark/light themes
```

## Tech Stack

**Backend:** Python 3.11+, FastAPI, SQLite (WAL mode), Pydantic
**Frontend:** HTML5, CSS3, vanilla JavaScript
**AI:** Multi-provider LLM abstraction, vector embeddings, RAG
**No external AI API keys required** — runs fully on local model

## Quick Start

```bash
cd backend
pip install fastapi uvicorn pydantic
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open http://localhost:8000

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/status` | Full system status |
| POST | `/api/chat` | Send message, get response |
| GET | `/api/chat/history` | Get conversation history |
| GET | `/api/agents` | List all 10 agents |
| GET | `/api/agents/{name}` | Get agent details |
| POST | `/api/agent/execute` | Execute task with agent mode |
| GET | `/api/agent/plan` | Create reasoning plan |
| GET | `/api/agent/tasks` | List all tasks |
| GET | `/api/tools` | List all 16 tools |
| POST | `/api/tools/execute` | Execute a tool |
| GET | `/api/tools/logs` | Get tool execution logs |
| POST | `/api/memory/store` | Store knowledge |
| POST | `/api/memory/search` | Search semantic memory |
| GET | `/api/memory/all` | Get all memory entries |
| DELETE | `/api/memory/{id}` | Delete memory entry |
| GET | `/api/memory/stats` | Memory statistics |
| GET/POST | `/api/settings` | User settings |

## Agent Modes

### Executive Mode (Default)
Coordinates all agents, delegates subtasks, consolidates results. Best for general queries and complex tasks.

### Direct Mode
Selects the single best agent for the task based on goal content. Faster for specific tasks.

### Autonomous Mode
Full pipeline: Planning → Research → Security Audit → Executive Consolidation → QA. Best for complex multi-step objectives.

## Example Usage

### Chat
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is machine learning?", "agent_mode": "executive"}'
```

### Execute with Agents
```bash
curl -X POST http://localhost:8000/api/agent/execute \
  -H "Content-Type: application/json" \
  -d '{"goal": "Calculate 25 * 18 + 7", "agent_mode": "direct"}'
```

### Use a Tool
```bash
curl -X POST http://localhost:8000/api/tools/execute \
  -H "Content-Type: application/json" \
  -d '{"tool": "web_search", "input": {"input": "Python programming"}}'
```

### Memory
```bash
curl -X POST http://localhost:8000/api/memory/store \
  -H "Content-Type: application/json" \
  -d '{"content": "Python is a versatile programming language."}'
```

## LLM Provider Support

The platform supports interchangeable LLM providers. Configure API keys via environment variables:

- `OPENAI_API_KEY` — OpenAI GPT models
- `ANTHROPIC_API_KEY` — Anthropic Claude models
- `GEMINI_API_KEY` — Google Gemini models

Without API keys, the platform uses a built-in local model that provides knowledge-based responses.

## Security Features

- **Input Validation:** Pydantic schemas, input sanitization
- **Prompt Injection Defense:** Pattern detection for injection attacks
- **SSRF Protection:** URL validation, IP range blocking
- **Sandboxed Code Execution:** Subprocess isolation with timeout
- **Permission-Controlled Tools:** safe, restricted, sensitive levels
- **Audit Logging:** All tool executions and sensitive actions logged
- **Rate Limiting:** 120 requests per minute per client
