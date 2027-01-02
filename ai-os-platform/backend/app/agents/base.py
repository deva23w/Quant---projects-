"""Base Agent class — all specialized agents inherit from this."""

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

from app.ai_engine.llm_router import LLMRouter
from app.ai_engine.prompt_manager import PromptManager
from app.ai_engine.response_builder import ResponseBuilder, AgentResponse
from app.tools.registry import ToolRegistry
from app.memory.working import WorkingMemory
from app.memory.semantic import SemanticMemory
from app.models.database import get_conn, save, query_one, gen_id, now

@dataclass
class AgentContext:
    """Shared context for agent execution."""
    conversation_id: str = ""
    user_id: str = ""
    goal: str = ""
    working_memory: list = field(default_factory=list)
    memory_context: str = ""
    parent_task_id: str = None

@dataclass
class AgentResult:
    """Result from an agent execution."""
    agent_name: str
    status: str  # completed, failed, partial
    response: str = ""
    steps: list = field(default_factory=list)
    tools_used: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

class BaseAgent(ABC):
    """Base class for all AI agents."""

    def __init__(self):
        self.llm_router = LLMRouter()
        self.prompt_manager = PromptManager()
        self.response_builder = ResponseBuilder()
        self.tool_registry = ToolRegistry()
        self.working_memory = WorkingMemory()
        self.semantic_memory = SemanticMemory()

    @property
    @abstractmethod
    def name(self) -> str:
        """Agent name."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Agent description."""
        pass

    @property
    def capabilities(self) -> list:
        """Agent capabilities."""
        return []

    def execute(self, goal: str, context: AgentContext = None) -> AgentResult:
        """Execute the agent on a goal."""
        context = context or AgentContext(goal=goal)
        context.goal = goal

        result = AgentResult(agent_name=self.name, status="completed")

        try:
            # Get memory context for this goal
            memory_context = self.semantic_memory.search(goal, top_k=3)
            if memory_context:
                memory_text = "\n".join(memory_context)
                context.memory_context = memory_text

            # Build prompt for this agent
            prompt_config = self.prompt_manager.adapt_for_agent(
                self.name, goal, context.working_memory, context.memory_context
            )

            # Generate response using LLM
            response_text = self.llm_router.generate(
                prompt=prompt_config["full_prompt"],
                system_prompt=prompt_config["system_prompt"],
                provider=None  # use default
            )

            result.response = response_text
            result.steps = [{"action": "llm_generation", "agent": self.name, "status": "completed"}]

            # Persist the result
            self._save_result(result, context)

        except Exception as e:
            result.status = "failed"
            result.errors.append(str(e))
            result.response = f"Agent '{self.name}' encountered an error: {str(e)}"

        return result

    def _save_result(self, result: AgentResult, context: AgentContext):
        """Save agent result to database."""
        conn = get_conn()
        save(conn, "tasks", {
            "id": gen_id(),
            "conversation_id": context.conversation_id,
            "agent_name": self.name,
            "goal": context.goal,
            "status": result.status,
            "plan": json.dumps(result.steps),
            "result": json.dumps({"response": result.response, "tools": result.tools_used}),
            "parent_task_id": context.parent_task_id or "",
            "created_at": now(),
            "completed_at": result.timestamp if result.status == "completed" else ""
        })
        conn.close()

    def execute_with_tools(self, goal: str, tool_name: str, tool_input: str,
                           context: AgentContext = None) -> AgentResult:
        """Execute a goal using a specific tool."""
        context = context or AgentContext(goal=goal)
        result = AgentResult(agent_name=self.name, status="completed")

        try:
            # Execute the tool
            tool_result = self.tool_registry.execute(tool_name, tool_input)
            result.tools_used.append(tool_name)
            result.steps.append({
                "action": "tool_execution",
                "tool": tool_name,
                "input": tool_input,
                "status": "completed"
            })

            # Build response with tool result
            response_text = self.llm_router.generate(
                prompt=f"Based on the following tool result, respond to the user's goal: {goal}\n\nTool: {tool_name}\nResult: {tool_result}",
                system_prompt=self.prompt_manager.select_system_prompt(self.name)
            )

            result.response = response_text
            self._save_result(result, context)

        except Exception as e:
            result.status = "failed"
            result.errors.append(str(e))
            result.response = f"Tool execution failed: {str(e)}"

        return result

    def get_metadata(self) -> dict:
        """Get agent metadata."""
        return {
            "name": self.name,
            "description": self.description,
            "capabilities": self.capabilities
        }
