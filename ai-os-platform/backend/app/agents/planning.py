"""Planning Agent — breaks complex objectives into executable subtasks."""

from app.agents.base import BaseAgent, AgentResult
from app.ai_engine.reasoning import ReasoningEngine

class PlanningAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "planning"

    @property
    def description(self) -> str:
        return "Breaks complex objectives into executable subtasks with priorities and dependencies."

    @property
    def capabilities(self) -> list:
        return ["task_decomposition", "prioritization", "dependency_mapping", "planning"]

    def execute(self, goal: str, context=None) -> AgentResult:
        """Create a structured plan for a complex objective."""
        result = AgentResult(agent_name=self.name, status="completed")

        try:
            reasoning = ReasoningEngine()
            chain = reasoning.decompose_goal(goal)
            complexity = reasoning.assess_complexity(goal)

            result.steps = [
                {"action": step.action, "description": step.description, "tool": step.tool, "status": "planned"}
                for step in chain.steps
            ]

            # Generate plan text
            plan_lines = [f"**Goal:** {goal}", f"**Complexity:** {complexity}", f"**Steps:**"]
            for step in chain.steps:
                plan_lines.append(f"  {step.step}. [{step.action}] {step.description}")

            result.response = "\n".join(plan_lines)

            # Also get LLM-enhanced plan
            llm_plan = self.llm_router.generate(
                prompt=f"Create a detailed execution plan for: {goal}\n\nPreliminary plan:\n{result.response}",
                system_prompt=self.prompt_manager.select_system_prompt("planning")
            )
            result.response = llm_plan

            self._save_result(result, context or type("C", (), {"goal": goal, "conversation_id": "", "parent_task_id": None})())

        except Exception as e:
            result.status = "failed"
            result.errors.append(str(e))
            result.response = f"Planning failed: {str(e)}"

        return result
