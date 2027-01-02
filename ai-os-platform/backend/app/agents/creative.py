"""Creative Agent — generates ideas, content, and innovative solutions."""

from app.agents.base import BaseAgent, AgentResult

class CreativeAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "creative"

    @property
    def description(self) -> str:
        return "Generates ideas, content, and innovative solutions."

    @property
    def capabilities(self) -> list:
        return ["ideation", "content_generation", "brainstorming", "innovative_solutions", "writing"]

    def execute(self, goal: str, context=None) -> AgentResult:
        """Generate creative content and ideas."""
        result = AgentResult(agent_name=self.name, status="completed")

        try:
            # Generate multiple creative options
            response = self.llm_router.generate(
                prompt=(
                    f"You are a creative assistant. Generate innovative ideas and content for the following request.\n\n"
                    f"Request: {goal}\n\n"
                    f"Provide multiple creative options with brief descriptions."
                ),
                system_prompt=self.prompt_manager.select_system_prompt("creative"),
                temperature=0.9
            )

            result.response = response
            result.steps.append({"action": "creative_generation", "status": "completed"})

            self._save_result(result, context or type("C", (), {"goal": goal, "conversation_id": "", "parent_task_id": None})())

        except Exception as e:
            result.status = "failed"
            result.errors.append(str(e))
            result.response = f"Creative agent error: {str(e)}"

        return result
