"""Memory Agent — manages user context and knowledge retrieval."""

from app.agents.base import BaseAgent, AgentResult
import json

class MemoryAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "memory"

    @property
    def description(self) -> str:
        return "Manages user context and knowledge retrieval across all memory layers."

    @property
    def capabilities(self) -> list:
        return ["context_retrieval", "memory_management", "knowledge_search", "context_compression"]

    def execute(self, goal: str, context=None) -> AgentResult:
        """Manage and retrieve memory context."""
        result = AgentResult(agent_name=self.name, status="completed")

        try:
            # Search all memory layers
            semantic_results = self.semantic_memory.search(goal, top_k=5)
            result.tools_used.append("semantic_memory")
            result.steps.append({"action": "semantic_search", "results": len(semantic_results), "status": "completed"})

            # Get episodic memory
            conn = self.semantic_memory.get_conn() if hasattr(self.semantic_memory, "get_conn") else None
            if conn:
                episodic = conn.execute(
                    "SELECT summary FROM episodic_memory WHERE summary LIKE ? ORDER BY created_at DESC LIMIT 3",
                    (f"%{goal[:50]}%",)
                ).fetchall()
                conn.close()
                result.steps.append({"action": "episodic_search", "results": len(episodic), "status": "completed"})

            # Build memory context response
            if semantic_results:
                memory_text = "\n\n".join(m["content"] for m in semantic_results if isinstance(m, dict))
                result.response = f"**Memory Retrieval Results for:** {goal}\n\n{memory_text}"
            else:
                result.response = self.llm_router.generate(
                    prompt=f"Retrieve and present relevant memory/context for: {goal}",
                    system_prompt=self.prompt_manager.select_system_prompt("memory")
                )

            self._save_result(result, context or type("C", (), {"goal": goal, "conversation_id": "", "parent_task_id": None})())

        except Exception as e:
            result.status = "failed"
            result.errors.append(str(e))
            result.response = f"Memory agent error: {str(e)}"

        return result
