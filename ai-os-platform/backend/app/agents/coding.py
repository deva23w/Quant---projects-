"""Coding Agent — writes, reviews, debugs, and improves software."""

from app.agents.base import BaseAgent, AgentResult

class CodingAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "coding"

    @property
    def description(self) -> str:
        return "Writes, reviews, debugs, and improves software code."

    @property
    def capabilities(self) -> list:
        return ["code_generation", "code_review", "debugging", "refactoring", "code_execution", "testing"]

    def execute(self, goal: str, context=None) -> AgentResult:
        """Generate, review, or debug code."""
        result = AgentResult(agent_name=self.name, status="completed")

        try:
            # If code execution is requested
            if any(kw in goal.lower() for kw in ["execute", "run", "test", "execute code"]):
                if self.tool_registry.has_tool("python_exec"):
                    # Extract code from goal
                    import re
                    code_match = re.search(r'```(?:python)?\n(.*?)\n```', goal, re.DOTALL)
                    if code_match:
                        code = code_match.group(1).strip()
                        result.tools_used.append("python_exec")
                        exec_result = self.tool_registry.execute("python_exec", code)
                        result.steps.append({"action": "code_execution", "status": "completed", "result": str(exec_result)[:500]})
                        result.response = f"Code execution result:\n{exec_result}"
                    else:
                        result.response = self.llm_router.generate(
                            prompt=f"Help with this coding task: {goal}",
                            system_prompt=self.prompt_manager.select_system_prompt("coding")
                        )
                else:
                    result.response = self.llm_router.generate(
                        prompt=f"Help with this coding task: {goal}",
                        system_prompt=self.prompt_manager.select_system_prompt("coding")
                    )
            else:
                response = self.llm_router.generate(
                    prompt=f"Help with this coding task: {goal}. Provide clean, well-commented code with explanations.",
                    system_prompt=self.prompt_manager.select_system_prompt("coding")
                )
                result.response = response
                result.steps.append({"action": "code_generation", "status": "completed"})

            self._save_result(result, context or type("C", (), {"goal": goal, "conversation_id": "", "parent_task_id": None})())

        except Exception as e:
            result.status = "failed"
            result.errors.append(str(e))
            result.response = f"Coding agent error: {str(e)}"

        return result
