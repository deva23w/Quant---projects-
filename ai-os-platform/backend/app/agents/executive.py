"""Executive Agent — coordinates all agents and delivers final consolidated results."""

from app.agents.base import BaseAgent, AgentResult
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class AgentDelegation:
    """A delegation from the executive to a sub-agent."""
    agent_name: str
    goal: str
    status: str = "pending"  # pending, delegated, completed, failed
    result: str = ""
    delegated_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

class ExecutiveAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "executive"

    @property
    def description(self) -> str:
        return "Coordinates all agents, delegates subtasks, and delivers consolidated final results."

    @property
    def capabilities(self) -> list:
        return ["coordination", "delegation", "consolidation", "planning", "execution", "result_synthesis"]

    def execute(self, goal: str, context=None) -> AgentResult:
        """Coordinate agents and deliver consolidated results."""
        result = AgentResult(agent_name=self.name, status="completed")

        try:
            # Assess complexity and determine which agents to invoke
            from app.ai_engine.reasoning import ReasoningEngine
            reasoning = ReasoningEngine()
            complexity = reasoning.assess_complexity(goal)

            delegations = []
            responses = []

            if complexity == "simple":
                # Direct response — no delegation needed
                response = self.llm_router.generate(
                    prompt=goal,
                    system_prompt=self.prompt_manager.select_system_prompt("executive")
                )
                result.response = response
                result.steps.append({"action": "direct_response", "complexity": complexity, "status": "completed"})

            elif complexity == "moderate":
                # Delegate to one specialized agent based on goal content
                agent_map = {
                    "research": ["research", "explain", "what is", "tell me"],
                    "coding": ["code", "program", "function", "script", "implement", "debug"],
                    "data_analyst": ["analyze", "calculate", "stats", "statistics", "sort"],
                    "planning": ["plan", "steps", "how to", "break down", "strategy"],
                    "creative": ["ideas", "brainstorm", "generate", "content", "write"],
                }

                selected_agent = None
                for agent, keywords in agent_map.items():
                    if any(kw in goal.lower() for kw in keywords):
                        selected_agent = agent
                        break

                if selected_agent:
                    from app.orchestration.orchestrator import Orchestrator
                    orchestrator = Orchestrator()
                    agent_instance = orchestrator.get_agent(selected_agent)
                    if agent_instance:
                        sub_result = agent_instance.execute(goal, context)
                        delegations.append(AgentDelegation(selected_agent, goal, "completed", sub_result.response))
                        responses.append(sub_result.response)
                        result.tools_used.append(selected_agent)
                        result.steps.append({
                            "action": "delegate",
                            "agent": selected_agent,
                            "status": sub_result.status,
                            "complexity": complexity
                        })

                if responses:
                    result.response = "\n\n---\n\n".join(responses)
                else:
                    result.response = self.llm_router.generate(
                        prompt=goal,
                        system_prompt=self.prompt_manager.select_system_prompt("executive")
                    )

            else:  # complex
                # Multi-agent delegation
                from app.orchestration.orchestrator import Orchestrator
                orchestrator = Orchestrator()

                plan_text = "N/A"
                research_text = "N/A"

                # Step 1: Plan
                planner = orchestrator.get_agent("planning")
                if planner:
                    plan_result = planner.execute(goal, context)
                    plan_text = plan_result.response
                    delegations.append(AgentDelegation("planning", goal, "completed", plan_text))
                    result.steps.append({"action": "planning", "status": "completed"})

                # Step 2: Research
                researcher = orchestrator.get_agent("research")
                if researcher:
                    research_result = researcher.execute(goal, context)
                    research_text = research_result.response
                    delegations.append(AgentDelegation("research", goal, "completed", research_text))
                    result.steps.append({"action": "research", "status": research_result.status})

                # Step 3: Synthesize
                response = self.llm_router.generate(
                    prompt=(
                        f"You are the executive agent. Synthesize the following agent outputs "
                        f"into a comprehensive, consolidated response to the user's goal.\n\n"
                        f"Goal: {goal}\n\n"
                        f"Plan: {plan_text}\n\n"
                        f"Research: {research_text}"
                    ),
                    system_prompt=self.prompt_manager.select_system_prompt("executive")
                )
                result.response = response
                result.steps.append({"action": "consolidation", "status": "completed"})

            # Save delegations info
            result.steps.append({"action": "delegation_summary", "delegations": len(delegations), "status": "completed"})

            self._save_result(result, context or type("C", (), {"goal": goal, "conversation_id": "", "parent_task_id": None})())

        except Exception as e:
            result.status = "failed"
            result.errors.append(str(e))
            result.response = f"Executive agent error: {str(e)}"

        return result
