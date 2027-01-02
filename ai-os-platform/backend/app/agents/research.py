"""Research Agent — conducts research, verifies information, synthesizes findings."""

from app.agents.base import BaseAgent, AgentResult

class ResearchAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "research"

    @property
    def description(self) -> str:
        return "Conducts research, verifies information, and synthesizes findings from available sources."

    @property
    def capabilities(self) -> list:
        return ["research", "verification", "synthesis", "web_search", "fact_checking"]

    def execute(self, goal: str, context=None) -> AgentResult:
        """Research a topic and synthesize findings."""
        result = AgentResult(agent_name=self.name, status="completed")

        try:
            # Try web search if available
            if self.tool_registry.has_tool("web_search"):
                search_result = self.tool_registry.execute("web_search", goal)
                result.tools_used.append("web_search")
                result.steps.append({
                    "action": "web_search",
                    "query": goal,
                    "status": "completed",
                    "result": str(search_result)[:500]
                })

                # Synthesize search results
                memory_context = self.semantic_memory.search(goal, top_k=3)
                prompt = f"Research the following topic and provide a comprehensive, synthesized answer:\n\nTopic: {goal}"
                if memory_context:
                    memory_text = " ".join(m["content"] for m in memory_context if isinstance(m, dict))
                    prompt += f"\n\nRelevant knowledge: {memory_text}"

                response = self.llm_router.generate(
                    prompt=prompt,
                    system_prompt=self.prompt_manager.select_system_prompt("research")
                )
                result.response = response
            else:
                # Fall back to knowledge base research
                memory_results = self.semantic_memory.search(goal, top_k=5)
                if memory_results:
                    knowledge = "\n\n".join(m["content"] for m in memory_results if isinstance(m, dict))
                    result.response = f"Based on available knowledge:\n\n{knowledge}"
                    result.steps.append({"action": "knowledge_retrieval", "status": "completed", "results": len(memory_results)})
                else:
                    result.response = self.llm_router.generate(
                        prompt=f"Provide a thorough research-style answer on: {goal}",
                        system_prompt=self.prompt_manager.select_system_prompt("research")
                    )
                    result.steps.append({"action": "llm_research", "status": "completed"})

            self._save_result(result, context or type("C", (), {"goal": goal, "conversation_id": "", "parent_task_id": None})())

        except Exception as e:
            result.status = "failed"
            result.errors.append(str(e))
            result.response = f"Research failed: {str(e)}"

        return result
