"""Structured Response Builder — formats responses with metadata and agent info."""

from dataclasses import dataclass, field, asdict
from datetime import datetime

@dataclass
class AgentResponse:
    """Structured response from an agent or orchestrator."""
    content: str
    agent: str = "system"
    model: str = "local"
    tool_used: str = None
    reasoning_steps: list = field(default_factory=list)
    confidence: float = 1.0
    errors: list = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def to_dict(self) -> dict:
        return asdict(self)

class ResponseBuilder:
    """Builds and formats structured responses."""

    def build_simple(self, content: str, agent: str = "system", model: str = "local") -> AgentResponse:
        """Build a simple response."""
        return AgentResponse(content=content, agent=agent, model=model)

    def build_with_tools(self, content: str, agent: str, tool: str,
                         tool_result: str, model: str = "local") -> AgentResponse:
        """Build a response that used a tool."""
        return AgentResponse(
            content=content,
            agent=agent,
            model=model,
            tool_used=tool,
            reasoning_steps=[{"action": "tool_execution", "tool": tool, "result": tool_result}]
        )

    def build_with_steps(self, content: str, agent: str, steps: list,
                         model: str = "local", confidence: float = 1.0) -> AgentResponse:
        """Build a response with reasoning steps."""
        return AgentResponse(
            content=content,
            agent=agent,
            model=model,
            reasoning_steps=steps,
            confidence=confidence
        )

    def build_error(self, error: str, agent: str = "system") -> AgentResponse:
        """Build an error response."""
        return AgentResponse(
            content=f"Error: {error}",
            agent=agent,
            confidence=0.0,
            errors=[error]
        )

    def format_for_chat(self, response: AgentResponse) -> dict:
        """Format a response for the chat API."""
        return {
            "content": response.content,
            "agent": response.agent,
            "model": response.model,
            "tool_used": response.tool_used,
            "reasoning_steps": response.reasoning_steps,
            "confidence": response.confidence,
            "timestamp": response.timestamp
        }
