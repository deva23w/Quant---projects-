"""
Advanced AI Chatbot — Conversation Engine
Handles multi-turn conversation with context memory, intent recognition,
knowledge base retrieval, and response generation.

Features:
- Multi-turn context memory (last N exchanges)
- Intent recognition (greeting, question, command, fallback)
- Knowledge base with fuzzy keyword matching
- Context-aware response generation
- Conversation persistence (SQLite)
"""

import re
import json
import math
from collections import defaultdict
from datetime import datetime
from models.database import get_conn

class ConversationEngine:
    """Core engine managing conversation state, intent, and responses."""

    def __init__(self, context_window=5):
        self.context_window = context_window
        self.intents = self._load_intents()
        self.knowledge_base = self._load_knowledge_base()
        self.skill_triggers = self._load_skill_triggers()

    def _load_intents(self):
        return {
            "greeting": {
                "patterns": [r"^(hi|hello|hey|good morning|good afternoon|good evening|yo|sup|howdy)\b",
                             r"^(hi|hello|hey)[!.?]*$"],
                "responses": [
                    "Hello! I'm your AI assistant. How can I help you today?",
                    "Hi there! What can I do for you?",
                    "Hey! Great to see you. What do you need help with?"
                ]
            },
            "farewell": {
                "patterns": [r"^(bye|goodbye|see ya|see you|later|take care|farewell)\b",
                             r"^(bye|goodbye)[!.?]*$"],
                "responses": [
                    "Goodbye! Feel free to come back anytime.",
                    "Take care! I'm here whenever you need me.",
                    "See you later! Have a great day."
                ]
            },
            "identity": {
                "patterns": [r"who are you", r"what are you", r"your name", r"what can you do",
                             r"what do you do", r"tell me about yourself"],
                "responses": [
                    "I'm an advanced AI chatbot built with a conversation engine that handles multi-turn dialogue, intent recognition, and context-aware responses. I can answer questions, discuss various topics, and help with tasks.",
                    "I'm an AI assistant designed for natural, context-aware conversations. I use intent recognition, a knowledge base, and memory of our conversation to give relevant responses."
                ]
            },
            "capabilities": {
                "patterns": [r"what can you do", r"your features", r"your capabilities",
                             r"help me", r"what do you support"],
                "responses": [
                    "I can: answer questions on many topics, remember our conversation context, recognize intent, search my knowledge base, and adapt responses based on what we've discussed. Ask me anything!",
                    "Here's what I can do: multi-turn conversation with memory, intent-based responses, knowledge base lookup, context-aware dialogue, and natural conversation flow. Try asking me something!"
                ]
            },
            "thanks": {
                "patterns": [r"thank", r"thanks", r"appreciate", r"cheers", r"thx"],
                "responses": [
                    "You're welcome! Happy to help.",
                    "Anytime! Let me know if you need anything else.",
                    "Glad I could help!"
                ]
            }
        }

    def _load_knowledge_base(self):
        """Knowledge base: topic → list of Q&A entries."""
        return {
            "python": [
                {"q": "what is python", "a": "Python is a high-level, interpreted programming language known for its readability and versatility. It's widely used for web development, data science, AI/ML, automation, scripting, and more."},
                {"q": "python features", "a": "Python features include dynamic typing, automatic memory management, a rich standard library, support for multiple programming paradigms, and a large ecosystem of third-party packages."},
                {"q": "python use cases", "a": "Python is used in web development (Django, Flask), data science (pandas, NumPy), machine learning (scikit-learn, TensorFlow), automation, scripting, game development, and scientific computing."},
            ],
            "ai": [
                {"q": "what is artificial intelligence", "a": "Artificial Intelligence (AI) is the simulation of human intelligence in machines that are programmed to think, learn, and make decisions — including reasoning, pattern recognition, and language understanding."},
                {"q": "what is machine learning", "a": "Machine Learning is a subset of AI where systems learn from data and improve their performance on a task without being explicitly programmed. It includes supervised, unsupervised, and reinforcement learning."},
                {"q": "what is deep learning", "a": "Deep Learning is a subset of machine learning that uses neural networks with multiple layers to model complex patterns in data. It powers advancements in image recognition, NLP, speech, and more."},
                {"q": "what is nlp", "a": "Natural Language Processing (NLP) is a branch of AI that enables computers to understand, interpret, and generate human language. It powers chatbots, translation, sentiment analysis, and text summarization."},
            ],
            "web": [
                {"q": "what is rest api", "a": "REST (Representational State Transfer) is an architectural style for designing web APIs. It uses HTTP methods (GET, POST, PUT, DELETE) to operate on resources identified by URLs, returning JSON or XML responses."},
                {"q": "what is flask", "a": "Flask is a lightweight Python web framework for building web applications and REST APIs. It's flexible, easy to learn, and scales well from simple scripts to complex applications."},
                {"q": "what is javascript", "a": "JavaScript is a high-level, dynamic programming language that runs in browsers and on servers (via Node.js). It powers interactive web pages, web applications, and server-side development."},
            ],
            "git": [
                {"q": "what is git", "a": "Git is a distributed version control system that tracks changes in source code. It enables collaborative development, branching, merging, and rollback of changes."},
                {"q": "what is github", "a": "GitHub is a web-based platform that hosts Git repositories, enabling collaboration, code review, issue tracking, and project management. It's the world's largest developer platform."},
            ],
            "database": [
                {"q": "what is sqlite", "a": "SQLite is a self-contained, serverless, zero-configuration SQL database engine. It stores data in a single file, making it ideal for embedded systems, prototypes, and small-to-medium applications."},
                {"q": "what is sql", "a": "SQL (Structured Query Language) is a standard language for managing and querying relational databases. It supports data definition, manipulation, querying, and access control."},
            ],
            "career": [
                {"q": "full stack developer skills", "a": "A full-stack developer needs: backend skills (Python/Node.js, REST APIs, databases), frontend skills (HTML/CSS/JavaScript, React), DevOps basics (Git, deployment, Linux), and soft skills like problem-solving and communication."},
                {"q": "how to become full stack developer", "a": "Start with programming fundamentals, learn frontend (HTML/CSS/JS), then backend (Python or Node.js, databases), then build full projects, learn DevOps basics, and build a portfolio on GitHub."},
            ]
        }

    def _load_skill_triggers(self):
        """Skill triggers: keywords → response generators."""
        return {
            "code": [r"write code", r"code example", r"program", r"script", r"implement", r"function",
                     r"write a", r"how to code", r"coding", r"programming"],
            "explain": [r"explain", r"what is", r"how does", r"tell me about", r"define", r"meaning of"],
            "compare": [r"compare", r"vs\.?", r"difference between", r"which is better"],
        }

    def detect_intent(self, message):
        """Detect the intent of a user message."""
        text = message.lower().strip()

        for intent, data in self.intents.items():
            for pattern in data["patterns"]:
                if re.search(pattern, text):
                    return intent, data["responses"]

        # Check if it's a knowledge base question
        kb_intent, kb_response = self.search_knowledge_base(text)
        if kb_intent:
            return kb_intent, [kb_response]

        return "fallback", self._generate_fallback(text)

    def search_knowledge_base(self, query):
        """Search the knowledge base using keyword scoring."""
        query_words = set(re.findall(r'\w+', query.lower()))

        best_score = 0
        best_response = None
        best_topic = None

        for topic, entries in self.knowledge_base.items():
            for entry in entries:
                entry_words = set(re.findall(r'\w+', entry["q"].lower()))
                # Score based on word overlap
                score = len(query_words & entry_words)
                if score > best_score:
                    best_score = score
                    best_response = entry["a"]
                    best_topic = topic

        # Also check topic keyword match
        topic_keywords = {
            "python": ["python", "programming language", "scripting"],
            "ai": ["ai", "artificial intelligence", "machine learning", "ml", "deep learning", "neural network", "nlp"],
            "web": ["rest", "api", "flask", "javascript", "html", "css", "web", "http", "node", "react"],
            "git": ["git", "github", "version control", "commit", "branch"],
            "database": ["database", "sqlite", "sql", "nosql", "mongodb", "mysql"],
            "career": ["career", "developer", "full stack", "job", "skills", "hire", "resume"],
        }

        for topic, keywords in topic_keywords.items():
            for kw in keywords:
                if kw in query.lower():
                    if topic in self.knowledge_base:
                        entry = self.knowledge_base[topic][0]
                        if best_score <= len(query_words & set(re.findall(r'\w+', entry["q"].lower()))):
                            return f"knowledge:{topic}", entry["a"]

        if best_score >= 2 and best_response:
            return f"knowledge", best_response

        return None, None

    def _generate_fallback(self, text):
        """Generate a context-aware fallback response."""
        fallbacks = [
            "I'm not entirely sure I caught that. Could you rephrase or ask about a topic like Python, AI, web development, Git, or databases?",
            "That's an interesting point! I can discuss Python, AI/ML, web development, Git, databases, or career development. What would you like to explore?",
            "I'd love to help with that. Let me know if you're curious about programming, AI, web technologies, or anything else — I have knowledge on all of these."
        ]
        return fallbacks

    def generate_response(self, message, conversation_history=None):
        """Generate a response to a user message, considering conversation context."""
        intent, responses = self.detect_intent(message)

        # If fallback, try to be context-aware
        if intent == "fallback":
            if conversation_history and len(conversation_history) > 0:
                last_topic = self._extract_topic_from_history(conversation_history)
                if last_topic:
                    return f"I see you were asking about {last_topic}. While I don't have a direct answer for that specific question, I can cover Python, AI, web development, Git, databases, or career topics. What would you like to dive into?"
            return responses[0]

        # Pick response — if we have context, try to vary
        if len(responses) > 1 and conversation_history:
            # Use context to pick a relevant response
            return responses[0]

        return responses[0]

    def _extract_topic_from_history(self, history):
        """Extract the topic from recent conversation for context."""
        for entry in reversed(history):
            text = entry.get("text", "").lower()
            for topic, keywords in {
                "python": ["python", "programming", "code"],
                "AI": ["ai", "machine learning", "neural", "model"],
                "web": ["api", "flask", "javascript", "http", "rest"],
                "Git": ["git", "github", "version"],
                "database": ["database", "sqlite", "sql"],
            }.items():
                for kw in keywords:
                    if kw in text:
                        return topic
        return None

    def get_context_summary(self, history):
        """Summarize the conversation context for the last N turns."""
        if not history:
            return "No prior conversation."
        recent = history[-self.context_window * 2:]
        return f"Recent conversation: {len(recent)} messages exchanged."

    def save_conversation(self, session_id, user_message, bot_response):
        """Save a conversation exchange to the database."""
        conn = get_conn()
        conn.execute(
            "INSERT INTO conversations (session_id, user_message, bot_response, created_at) VALUES (?,?,?,?)",
            (session_id, user_message, bot_response, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.commit()
        conn.close()

    def get_conversation_history(self, session_id, limit=10):
        """Get recent conversation history for a session."""
        conn = get_conn()
        rows = conn.execute(
            "SELECT user_message, bot_response, created_at FROM conversations "
            "WHERE session_id=? ORDER BY created_at DESC LIMIT ?",
            (session_id, limit)
        ).fetchall()
        conn.close()
        return [{"user": r[0], "bot": r[1], "time": r[2]} for r in reversed(rows)]
