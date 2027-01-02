"""Adaptive Prompt Management — builds and manages prompts for different contexts."""

from datetime import datetime

class PromptManager:
    """Manages prompt construction, adaptation, and context injection."""

    SYSTEM_PROMPTS = {
        "default": "You are an advanced AI OS Platform assistant. You help users with research, coding, data analysis, planning, and general questions. Be concise, accurate, and helpful.",
        "research": "You are a research specialist. Provide thorough, well-sourced answers. Synthesize information clearly and note uncertainties.",
        "coding": "You are a senior software engineer. Provide clean, well-commented code with best practices. Explain your reasoning briefly.",
        "data": "You are a data analyst. Provide clear analysis, statistics, and insights. Use structured formatting.",
        "planning": "You are a strategic planner. Break down complex objectives into clear, actionable steps with priorities and dependencies.",
    }

    def __init__(self, context_window_size: int = 8192):
        self.context_window_size = context_window_size

    def build_prompt(self, user_message: str, system_prompt: str = "",
                     context: list = None, memory_context: str = "") -> str:
        """Build a complete prompt with context, memory, and user message."""
        parts = []

        if system_prompt:
            parts.append(f"[SYSTEM]\n{system_prompt}")

        if memory_context:
            parts.append(f"[RELEVANT MEMORY]\n{memory_context}")

        if context:
            # Include recent conversation context
            recent_context = context[-6:]  # last 6 messages
            context_text = "\n".join(
                f"{c.get('role', 'user')}: {c.get('content', '')}"
                for c in recent_context
            )
            if context_text:
                parts.append(f"[CONVERSATION CONTEXT]\n{context_text}")

        parts.append(f"[USER]\n{user_message}")

        return "\n\n".join(parts)

    def select_system_prompt(self, agent_type: str = "default") -> str:
        """Select the appropriate system prompt based on agent type."""
        return self.SYSTEM_PROMPTS.get(agent_type, self.SYSTEM_PROMPTS["default"])

    def truncate_to_window(self, text: str) -> str:
        """Truncate text to fit within the context window."""
        if len(text) <= self.context_window_size:
            return text
        # Keep the beginning and end, truncate the middle
        half = self.context_window_size // 2
        return text[:half] + "\n...[truncated]...\n" + text[-half:]

    def adapt_for_agent(self, agent_name: str, user_message: str, context: list = None,
                        memory_context: str = "") -> dict:
        """Build a complete prompt configuration for a specific agent."""
        agent_prompts = {
            "executive": self.SYSTEM_PROMPTS["default"],
            "research": self.SYSTEM_PROMPTS["research"],
            "coding": self.SYSTEM_PROMPTS["coding"],
            "data_analyst": self.SYSTEM_PROMPTS["data"],
            "planning": self.SYSTEM_PROMPTS["planning"],
            "qa": "You are a quality assurance specialist. Verify the accuracy and completeness of information. Flag errors and suggest improvements.",
            "security": "You are a security auditor. Identify potential risks, validate permissions, and ensure safe execution.",
            "creative": "You are a creative assistant. Generate innovative ideas, content, and solutions. Think outside the box.",
            "browser": "You are a web navigation specialist. Retrieve and summarize information from authorized web sources.",
            "memory": "You are a memory manager. Retrieve and organize relevant context and knowledge.",
        }

        system_prompt = agent_prompts.get(agent_name, self.SYSTEM_PROMPTS["default"])
        full_prompt = self.build_prompt(user_message, system_prompt, context, memory_context)

        return {
            "system_prompt": system_prompt,
            "full_prompt": self.truncate_to_window(full_prompt),
            "agent": agent_name,
        }
