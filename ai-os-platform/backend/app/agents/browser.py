"""Browser Agent — navigates authorized websites and retrieves information."""

from app.agents.base import BaseAgent, AgentResult

class BrowserAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "browser"

    @property
    def description(self) -> str:
        return "Navigates authorized websites and retrieves information."

    @property
    def capabilities(self) -> list:
        return ["web_navigation", "web_scraping", "information_retrieval", "url_validation"]

    def execute(self, goal: str, context=None) -> AgentResult:
        """Navigate the web to retrieve information."""
        result = AgentResult(agent_name=self.name, status="completed")

        try:
            # Use web_search tool to find information
            if self.tool_registry.has_tool("web_search"):
                search_result = self.tool_registry.execute("web_search", goal)
                result.tools_used.append("web_search")
                result.steps.append({"action": "web_navigation", "query": goal, "status": "completed"})

                # Synthesize results
                response = self.llm_router.generate(
                    prompt=f"Based on the following web search results, answer the user's request:\n\nRequest: {goal}\n\nResults: {search_result}",
                    system_prompt=self.prompt_manager.select_system_prompt("browser")
                )
                result.response = response
            else:
                # Fallback: use LLM knowledge
                memory_results = self.semantic_memory.search(goal, top_k=3)
                if memory_results:
                    result.response = f"Based on retrieved knowledge:\n\n{' '.join(memory_results)}"
                    result.steps.append({"action": "memory_retrieval", "status": "completed"})
                else:
                    result.response = self.llm_router.generate(
                        prompt=f"Retrieve and present information about: {goal}",
                        system_prompt=self.prompt_manager.select_system_prompt("browser")
                    )

            self._save_result(result, context or type("C", (), {"goal": goal, "conversation_id": "", "parent_task_id": None})())

        except Exception as e:
            result.status = "failed"
            result.errors.append(str(e))
            result.response = f"Browser agent error: {str(e)}"

        return result
