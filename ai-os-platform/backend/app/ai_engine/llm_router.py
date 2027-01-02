"""LLM Router — Multi-provider LLM abstraction with interchangeable models.

Supports: OpenAI, Anthropic, Google Gemini, Local model (rule-based fallback).
Each provider implements the same interface so they can be swapped at runtime.
"""

import json
import re
import hashlib
from abc import ABC, abstractmethod
from typing import Optional
from app.config import settings

class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    def generate(self, prompt: str, system_prompt: str = "", temperature: float = 0.7,
                 max_tokens: int = 2000) -> str:
        """Generate a response."""
        pass

    @abstractmethod
    def name(self) -> str:
        """Return the provider name."""
        pass

class LocalLLMProvider(LLMProvider):
    """Local rule-based LLM provider — works without any API keys.

    Uses pattern matching, knowledge base lookup, and template-based generation
    to produce contextual responses. This ensures the platform is fully functional
    without external API dependencies.
    """

    KNOWLEDGE = {
        "python": {
            "keywords": ["python", "python3", "python 3"],
            "response": "Python is a high-level, interpreted programming language known for readability and versatility. Key features include dynamic typing, automatic memory management, a rich standard library, and support for multiple programming paradigms. It's widely used in web development (Flask, Django), data science (pandas, NumPy), AI/ML, automation, and scripting."
        },
        "ai": {
            "keywords": ["ai", "artificial intelligence", "machine learning", "ml", "deep learning", "neural network", "nlp"],
            "response": "Artificial Intelligence (AI) encompasses techniques that enable machines to simulate human intelligence — reasoning, learning, perception, and language understanding. Machine Learning is a subset where systems learn from data. Deep Learning uses multi-layer neural networks for complex patterns. NLP handles language understanding and generation."
        },
        "api": {
            "keywords": ["api", "rest", "rest api", "http", "endpoint", "json"],
            "response": "A REST API (Representational State Transfer) is an architectural style for web APIs using HTTP methods (GET, POST, PUT, DELETE) to operate on resources identified by URLs. It returns JSON or XML responses and is stateless — each request contains all necessary information. Key principles: client-server separation, statelessness, cacheability, uniform interface."
        },
        "database": {
            "keywords": ["database", "sqlite", "postgresql", "sql", "nosql", "mongodb"],
            "response": "A database is a structured system for storing and retrieving data. SQL databases (PostgreSQL, SQLite, MySQL) use tables with rows and columns and SQL for queries. NoSQL databases (MongoDB) use flexible document structures. SQLite is a self-contained, serverless database ideal for embedded systems. PostgreSQL is a powerful open-source relational database with advanced features."
        },
        "agent": {
            "keywords": ["agent", "multi-agent", "agents", "orchestr"],
            "response": "A multi-agent AI system consists of specialized agents that collaborate to solve complex problems. Each agent has a specific role (research, coding, analysis, planning, etc.) and communicates through a shared context. An orchestrator coordinates task assignment, execution, and result consolidation. This architecture enables parallel processing, specialized expertise, and robust error handling."
        },
        "memory": {
            "keywords": ["memory", "rag", "embedding", "vector", "retrieval"],
            "response": "The AI OS memory system uses three layers: Working Memory (current conversation context), Episodic Memory (past conversations and task results), and Semantic Memory (persistent knowledge with vector embeddings). RAG (Retrieval-Augmented Generation) uses embeddings to retrieve relevant information from semantic memory to enhance responses with grounded context."
        },
    }

    TEMPLATES = {
        "greeting": ["Hello! I'm your AI OS assistant. How can I help you today?",
                     "Hi there! What would you like to explore or accomplish?"],
        "farewell": ["Goodbye! Feel free to return anytime.", "Take care! I'm here when you need me."],
        "identity": ["I'm an AI OS Platform assistant — a modular, multi-agent AI system with 10 specialized agents, tool integration, memory, and multi-provider LLM support. I can research, code, analyze data, plan, and execute complex tasks."],
        "capabilities": ["I can: engage in context-aware conversation, research topics, write and debug code, analyze data, plan multi-step tasks, manage memory, and coordinate specialized agents. Try asking me to research something, explain a concept, or help with a complex task."],
        "thanks": ["You're welcome! Happy to help.", "Anytime! Let me know if you need anything else."],
    }

    def generate(self, prompt: str, system_prompt: str = "", temperature: float = 0.7,
                 max_tokens: int = 2000) -> str:
        """Generate a response using local knowledge base and templates."""
        text = prompt.lower().strip()

        # Check for knowledge base matches
        for topic, data in self.KNOWLEDGE.items():
            for kw in data["keywords"]:
                if kw in text:
                    return data["response"]

        # Check for template intents
        if re.search(r'^(hi|hello|hey)\b', text):
            return self.TEMPLATES["greeting"][0]
        if re.search(r'^(bye|goodbye|see you)\b', text):
            return self.TEMPLATES["farewell"][0]
        if re.search(r"who are you|what are you|your name", text):
            return self.TEMPLATES["identity"][0]
        if re.search(r"what can you do|your features|your capabilities", text):
            return self.TEMPLATES["capabilities"][0]
        if re.search(r"thank|thanks|appreciate", text):
            return self.TEMPLATES["thanks"][0]

        # Default — contextual response
        return (f"I understand you're asking about: \"{prompt}\". "
                f"As an AI OS Platform assistant, I can help research this topic, "
                f"break it down into steps, or coordinate specialized agents to work on it. "
                f"Could you provide more detail about what you'd like to achieve?")

    def name(self) -> str:
        return "local"


class OpenAILLMProvider(LLMProvider):
    """OpenAI GPT provider."""

    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        self.api_key = api_key
        self.model = model

    def generate(self, prompt: str, system_prompt: str = "", temperature: float = 0.7,
                 max_tokens: int = 2000) -> str:
        if not self.api_key:
            return "OpenAI API key not configured. Using local model fallback."
        try:
            import urllib.request
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            data = json.dumps({
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens
            }).encode()

            req = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions",
                data=data,
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read())
                return result["choices"][0]["message"]["content"]
        except Exception as e:
            return f"OpenAI request failed: {str(e)}"

    def name(self) -> str:
        return "openai"


class AnthropicLLMProvider(LLMProvider):
    """Anthropic Claude provider."""

    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-latest"):
        self.api_key = api_key
        self.model = model

    def generate(self, prompt: str, system_prompt: str = "", temperature: float = 0.7,
                 max_tokens: int = 2000) -> str:
        if not self.api_key:
            return "Anthropic API key not configured. Using local model fallback."
        try:
            import urllib.request
            data = json.dumps({
                "model": self.model,
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": temperature,
            }).encode()
            headers = {"Content-Type": "application/json", "x-api-key": self.api_key,
                       "anthropic-version": "2023-06-01"}
            if system_prompt:
                data = json.dumps({
                    "model": self.model,
                    "max_tokens": max_tokens,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": temperature,
                }).encode()

            req = urllib.request.Request(
                "https://api.anthropic.com/v1/messages",
                data=data, headers=headers, method="POST"
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read())
                return result["content"][0]["text"]
        except Exception as e:
            return f"Anthropic request failed: {str(e)}"

    def name(self) -> str:
        return "anthropic"


class GeminiLLMProvider(LLMProvider):
    """Google Gemini provider."""

    def __init__(self, api_key: str, model: str = "gemini-1.5-flash"):
        self.api_key = api_key
        self.model = model

    def generate(self, prompt: str, system_prompt: str = "", temperature: float = 0.7,
                 max_tokens: int = 2000) -> str:
        if not self.api_key:
            return "Gemini API key not configured. Using local model fallback."
        try:
            import urllib.request
            system_text = f"{system_prompt}\n\n" if system_prompt else ""
            data = json.dumps({
                "contents": [{"parts": [{"text": f"{system_text}{prompt}"}]}],
                "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens}
            }).encode()
            req = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
                data=data,
                headers={"Content-Type": "application/json", "x-goog-api-key": self.api_key},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read())
                return result["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            return f"Gemini request failed: {str(e)}"

    def name(self) -> str:
        return "gemini"


class LLMRouter:
    """Routes requests to the appropriate LLM provider."""

    def __init__(self):
        self.providers = {
            "local": LocalLLMProvider(),
        }
        if settings.openai_api_key:
            self.providers["openai"] = OpenAILLMProvider(settings.openai_api_key)
        if settings.anthropic_api_key:
            self.providers["anthropic"] = AnthropicLLMProvider(settings.anthropic_api_key)
        if settings.gemini_api_key:
            self.providers["gemini"] = GeminiLLMProvider(settings.gemini_api_key)

    def get_provider(self, name: str = None) -> LLMProvider:
        """Get a provider by name, or the default."""
        if name and name in self.providers:
            return self.providers[name]
        return self.providers.get(settings.default_model, self.providers["local"])

    def generate(self, prompt: str, provider: str = None, system_prompt: str = "",
                 temperature: float = 0.7, max_tokens: int = 2000) -> str:
        """Generate a response using the specified or default provider."""
        llm = self.get_provider(provider)
        return llm.generate(prompt, system_prompt, temperature, max_tokens)

    def get_available_providers(self) -> list:
        """List available providers."""
        return list(self.providers.keys())
