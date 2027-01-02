"""Central AI Orchestrator — coordinates all agents, tools, and execution modes.

Supports sequential, parallel, hierarchical, and collaborative agent execution.
"""

import json
import asyncio
import threading
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from app.agents.executive import ExecutiveAgent
from app.agents.planning import PlanningAgent
from app.agents.research import ResearchAgent
from app.agents.coding import CodingAgent
from app.agents.data_analyst import DataAnalystAgent
from app.agents.browser import BrowserAgent
from app.agents.memory import MemoryAgent
from app.agents.qa import QAAgent
from app.agents.security_agent import SecurityAgent
from app.agents.creative import CreativeAgent
from app.agents.base import BaseAgent
from app.ai_engine.reasoning import ReasoningEngine
from app.ai_engine.llm_router import LLMRouter
from app.ai_engine.response_builder import ResponseBuilder
from app.tools.registry import ToolRegistry
from app.memory.semantic import SemanticMemory

@dataclass
class OrchestrationResult:
    """Result of an orchestration execution."""
    goal: str
    status: str  # completed, failed, partial
    response: str = ""
    agents_used: list = field(default_factory=list)
    tools_used: list = field(default_factory=list)
    steps: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    duration_ms: int = 0
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

class Orchestrator:
    """Central orchestration engine for the AI OS Platform."""

    def __init__(self):
        self.agents: dict[str, BaseAgent] = {}
        self.reasoning_engine = ReasoningEngine()
        self.llm_router = LLMRouter()
        self.response_builder = ResponseBuilder()
        self.tool_registry = ToolRegistry()
        self.semantic_memory = SemanticMemory()
        self._register_agents()

    def _register_agents(self):
        """Register all specialized agents."""
        self.agents["executive"] = ExecutiveAgent()
        self.agents["planning"] = PlanningAgent()
        self.agents["research"] = ResearchAgent()
        self.agents["coding"] = CodingAgent()
        self.agents["data_analyst"] = DataAnalystAgent()
        self.agents["browser"] = BrowserAgent()
        self.agents["memory"] = MemoryAgent()
        self.agents["qa"] = QAAgent()
        self.agents["security"] = SecurityAgent()
        self.agents["creative"] = CreativeAgent()

    def get_agent(self, name: str) -> Optional[BaseAgent]:
        """Get an agent by name."""
        return self.agents.get(name)

    def get_all_agents(self) -> list:
        """Get all registered agents with metadata."""
        return [agent.get_metadata() for agent in self.agents.values()]

    def list_agent_names(self) -> list:
        """List all agent names."""
        return list(self.agents.keys())

    def execute(self, goal: str, agent_mode: str = "executive",
                conversation_id: str = "", user_id: str = "") -> OrchestrationResult:
        """Execute a goal using the specified agent mode.

        agent_mode:
        - executive: Coordinate all agents (default)
        - direct: Use a single agent based on goal content
        - autonomous: Full autonomous planning + execution + QA
        """
        start_time = datetime.now()
        result = OrchestrationResult(goal=goal, status="completed")

        try:
            if agent_mode == "executive":
                self._execute_executive(goal, result, conversation_id, user_id)
            elif agent_mode == "direct":
                self._execute_direct(goal, result, conversation_id, user_id)
            elif agent_mode == "autonomous":
                self._execute_autonomous(goal, result, conversation_id, user_id)
            else:
                self._execute_executive(goal, result, conversation_id, user_id)

        except Exception as e:
            result.status = "failed"
            result.errors.append(str(e))
            result.response = f"Orchestration error: {str(e)}"

        result.duration_ms = int((datetime.now() - start_time).total_seconds() * 1000)
        return result

    def _execute_executive(self, goal: str, result: OrchestrationResult,
                           conversation_id: str, user_id: str):
        """Executive mode: delegate to appropriate agents and consolidate."""
        executive = self.agents["executive"]
        sub_result = executive.execute(goal, type("C", (), {
            "goal": goal, "conversation_id": conversation_id,
            "user_id": user_id, "parent_task_id": None
        })())

        result.response = sub_result.response
        result.agents_used = [sub_result.agent_name]
        result.tools_used = sub_result.tools_used
        result.steps = sub_result.steps
        if sub_result.errors:
            result.errors = sub_result.errors
            result.status = "partial" if sub_result.status == "failed" else "completed"
        else:
            result.status = "completed"

    def _execute_direct(self, goal: str, result: OrchestrationResult,
                        conversation_id: str, user_id: str):
        """Direct mode: pick the best single agent for the goal."""
        agent_map = [
            ("research", ["research", "explain", "what is", "tell me about", "understand"]),
            ("coding", ["code", "program", "function", "script", "implement", "debug", "test"]),
            ("data_analyst", ["analyze", "calculate", "stats", "statistics", "sort", "data"]),
            ("planning", ["plan", "steps", "how to", "break down", "strategy", "roadmap"]),
            ("creative", ["ideas", "brainstorm", "generate", "content", "write", "creative"]),
            ("browser", ["web", "search", "look up", "find online", "navigate"]),
            ("qa", ["verify", "validate", "quality", "check", "review"]),
            ("security", ["security", "audit", "permission", "risk", "vulnerability"]),
            ("memory", ["remember", "recall", "context", "memory", "previous"]),
        ]

        selected_agent = None
        goal_lower = goal.lower()
        for agent_name, keywords in agent_map:
            if any(kw in goal_lower for kw in keywords):
                selected_agent = agent_name
                break

        if selected_agent:
            agent = self.agents[selected_agent]
            sub_result = agent.execute(goal, type("C", (), {
                "goal": goal, "conversation_id": conversation_id,
                "user_id": user_id, "parent_task_id": None
            })())
            result.response = sub_result.response
            result.agents_used = [selected_agent]
            result.tools_used = sub_result.tools_used
            result.steps = sub_result.steps
            if sub_result.errors:
                result.errors = sub_result.errors
                result.status = "partial"
            else:
                result.status = "completed"
        else:
            # Fallback to executive
            self._execute_executive(goal, result, conversation_id, user_id)

    def _execute_autonomous(self, goal: str, result: OrchestrationResult,
                           conversation_id: str, user_id: str):
        """Autonomous mode: plan → execute → QA → deliver."""
        ctx = type("C", (), {
            "goal": goal, "conversation_id": conversation_id,
            "user_id": user_id, "parent_task_id": None
        })()

        # Step 1: Plan
        planner = self.agents["planning"]
        plan_result = planner.execute(goal, ctx)
        result.agents_used.append("planning")
        result.steps.append({"action": "planning", "status": plan_result.status,
                           "response": plan_result.response[:200]})

        # Step 2: Research
        researcher = self.agents["research"]
        research_result = researcher.execute(goal, ctx)
        result.agents_used.append("research")
        result.tools_used.extend(research_result.tools_used)
        result.steps.append({"action": "research", "status": research_result.status,
                           "response": research_result.response[:200]})

        # Step 3: Security check
        security_agent = self.agents["security"]
        security_result = security_agent.execute(goal, ctx)
        result.agents_used.append("security")
        result.steps.append({"action": "security_audit", "status": security_result.status,
                           "response": security_result.response[:200]})

        # Step 4: Consolidate
        executive = self.agents["executive"]
        # Use LLM to synthesize all results
        synthesis_prompt = (
            f"Synthesize a comprehensive response to the user's goal based on all agent outputs.\n\n"
            f"Goal: {goal}\n\n"
            f"Plan: {plan_result.response}\n\n"
            f"Research: {research_result.response}\n\n"
            f"Security Assessment: {security_result.response}"
        )

        final_response = self.llm_router.generate(
            prompt=synthesis_prompt,
            system_prompt=self.response_builder.build_simple("").agent if False else
            "You are the executive agent. Synthesize all agent outputs into a clear, comprehensive response."
        )

        result.response = final_response
        result.agents_used.append("executive")
        result.steps.append({"action": "consolidation", "status": "completed"})

        # Step 5: Quality check
        qa_agent = self.agents["qa"]
        qa_result = qa_agent.execute(final_response, ctx)
        result.agents_used.append("qa")
        result.steps.append({"action": "quality_check", "status": qa_result.status})

        result.status = "completed"

    def execute_parallel(self, goals: list, agent_modes: list = None) -> list:
        """Execute multiple goals in parallel using threads."""
        results = []
        threads = []
        thread_results = [None] * len(goals)

        def run_goal(idx, goal, mode):
            thread_results[idx] = self.execute(goal, mode or "executive")

        for i, (goal, mode) in enumerate(zip(goals, agent_modes or ["executive"] * len(goals))):
            t = threading.Thread(target=run_goal, args=(i, goal, mode))
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        return [r for r in thread_results if r is not None]
