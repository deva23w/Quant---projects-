# Advanced AI Chatbot

A production-grade **AI chatbot** with multi-turn conversation, context memory, intent recognition, knowledge base retrieval, and a full interactive chat UI.

## What It Does

A complete conversational AI system that:
- **Holds multi-turn conversations** with context memory (remembers last N exchanges)
- **Recognizes intent** — greeting, farewell, identity, capabilities, thanks, knowledge questions
- **Searches a knowledge base** with keyword scoring across 6 topics: Python, AI/ML, Web Dev, Git, Databases, Career
- **Generates context-aware responses** — adapts based on conversation history
- **Persists conversations** — all exchanges saved to SQLite, retrievable by session
- **Full chat UI** — typing indicator, quick-action buttons, message history, session persistence

## Architecture

```
advanced-ai-chatbot/
├── backend/
│   ├── app.py                  # Flask application factory
│   ├── engine/
│   │   └── conversation.py     # Core engine: intent, knowledge base, context, responses
│   ├── models/
│   │   └── database.py         # SQLite: conversations + sessions tables
│   └── routes/
│       └── chat.py             # REST API: /chat, /history, /session, /stats
├── frontend/
│   ├── templates/
│   │   └── index.html          # Full chat UI
│   └── static/
│       ├── style.css           # Chat interface styling
│       └── app.js              # Chat logic, API calls, typing indicator
├── tests/
└── README.md
```

## Tech Stack
- **Backend:** Python 3.10+, Flask, SQLite (WAL mode), Flask-CORS
- **Frontend:** HTML5, CSS3, vanilla JavaScript

## Quick Start

```bash
cd advanced-ai-chatbot/backend
pip install flask flask-cors
python app.py
```

Open http://localhost:5002

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/chat` | Send message, get response (returns session_id) |
| GET | `/api/history?session_id=` | Get conversation history |
| POST | `/api/session` | Create new conversation session |
| GET | `/api/stats` | Get chatbot statistics |

## Features

### Intent Recognition
- **Greeting** — "hello", "hi", "hey"
- **Farewell** — "bye", "goodbye"
- **Identity** — "who are you", "what can you do"
- **Capabilities** — "what can you do", "help me"
- **Thanks** — "thank you", "thanks"
- **Knowledge** — any question matched against the knowledge base
- **Fallback** — context-aware response when no intent matches

### Knowledge Base (6 Topics)
- **Python** — what it is, features, use cases
- **AI** — artificial intelligence, machine learning, deep learning, NLP
- **Web** — REST API, Flask, JavaScript
- **Git** — version control, GitHub
- **Database** — SQLite, SQL
- **Career** — full-stack developer skills, how to become one

### Context Memory
The engine remembers the last 5 exchanges and uses them to:
- Vary responses for repeated intents
- Provide context-aware fallback responses
- Track conversation topics for continuity

## Example API Call

```bash
curl -X POST http://localhost:5002/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is machine learning?"}'
```

Response:
```json
{
    "response": "Machine Learning is a subset of AI where systems learn from data...",
    "session_id": "a1b2c3d4",
    "intent": "knowledge",
    "timestamp": "2026-12-18 10:30:00"
}
```
