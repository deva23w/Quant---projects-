"""Data Analyst Agent — analyzes datasets, performs calculations, generates reports."""

from app.agents.base import BaseAgent, AgentResult

class DataAnalystAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "data_analyst"

    @property
    def description(self) -> str:
        return "Analyzes datasets, performs calculations, and generates data reports."

    @property
    def capabilities(self) -> list:
        return ["data_analysis", "calculations", "statistics", "reporting", "data_visualization"]

    def execute(self, goal: str, context=None) -> AgentResult:
        """Analyze data and generate insights."""
        result = AgentResult(agent_name=self.name, status="completed")

        try:
            # Use available tools for data analysis
            if self.tool_registry.has_tool("text_stats"):
                stats_result = self.tool_registry.execute("text_stats", goal)
                result.tools_used.append("text_stats")
                result.steps.append({"action": "data_analysis", "status": "completed", "result": str(stats_result)[:500]})

                # Generate analysis report
                response = self.llm_router.generate(
                    prompt=f"Analyze the following data and provide insights:\n\nData/Text: {goal}\n\nAnalysis: {stats_result}",
                    system_prompt=self.prompt_manager.select_system_prompt("data")
                )
                result.response = response
            elif self.tool_registry.has_tool("calculator"):
                import re
                expr = re.search(r'\d[\d\s+\-*/().,]*\d|\d', goal)
                if expr:
                    calc_result = self.tool_registry.execute("calculator", expr.group().strip())
                    result.tools_used.append("calculator")
                    result.steps.append({"action": "calculation", "status": "completed", "result": str(calc_result)[:500]})
                    result.response = f"Calculation result: {calc_result}"
                else:
                    result.response = self.llm_router.generate(
                        prompt=f"Analyze and provide data insights for: {goal}",
                        system_prompt=self.prompt_manager.select_system_prompt("data")
                    )
            else:
                result.response = self.llm_router.generate(
                    prompt=f"Analyze and provide data insights for: {goal}",
                    system_prompt=self.prompt_manager.select_system_prompt("data")
                )

            self._save_result(result, context or type("C", (), {"goal": goal, "conversation_id": "", "parent_task_id": None})())

        except Exception as e:
            result.status = "failed"
            result.errors.append(str(e))
            result.response = f"Data analysis failed: {str(e)}"

        return result
