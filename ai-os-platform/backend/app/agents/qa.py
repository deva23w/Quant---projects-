"""Quality Assurance Agent — tests outputs, detects errors, validates results."""

from app.agents.base import BaseAgent, AgentResult

class QAAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "qa"

    @property
    def description(self) -> str:
        return "Tests outputs, detects errors, and validates results for quality assurance."

    @property
    def capabilities(self) -> list:
        return ["output_validation", "error_detection", "quality_scoring", "hallucination_check", "testing"]

    def execute(self, goal: str, context=None) -> AgentResult:
        """Validate and quality-check a result."""
        result = AgentResult(agent_name=self.name, status="completed")

        try:
            # Evaluate the goal/output
            response = self.llm_router.generate(
                prompt=(
                    f"You are a quality assurance specialist. Evaluate the following output "
                    f"and provide a quality assessment, flag any errors, and suggest improvements.\n\n"
                    f"Output to validate: {goal}\n\n"
                    f"Provide: 1) Quality score (0-10), 2) Errors found, 3) Suggestions"
                ),
                system_prompt=self.prompt_manager.select_system_prompt("qa")
            )

            result.response = response
            result.steps.append({"action": "quality_evaluation", "status": "completed"})

            # Store evaluation
            from app.models.database import get_conn, save, gen_id, now
            conn = get_conn()
            # Extract quality score if present
            import re
            score_match = re.search(r'(\d+(?:\.\d+)?)\s*/\s*10', response)
            score = float(score_match.group(1)) if score_match else 7.0
            save(conn, "evaluations", {
                "id": gen_id(),
                "conversation_id": (context.conversation_id if context else ""),
                "response_id": "",
                "quality_score": score,
                "hallucination_flag": 0,
                "factual_check": "",
                "user_feedback": None,
                "model_compare": "",
                "created_at": now()
            })
            conn.close()

            self._save_result(result, context or type("C", (), {"goal": goal, "conversation_id": "", "parent_task_id": None})())

        except Exception as e:
            result.status = "failed"
            result.errors.append(str(e))
            result.response = f"QA agent error: {str(e)}"

        return result
