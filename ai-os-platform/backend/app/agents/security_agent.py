"""Security Agent — audits permissions, code, tools, and execution risks."""

from app.agents.base import BaseAgent, AgentResult
import re

class SecurityAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "security"

    @property
    def description(self) -> str:
        return "Audits permissions, code, tools, and execution risks for security compliance."

    @property
    def capabilities(self) -> list:
        return ["permission_audit", "code_security_review", "tool_risk_assessment", "compliance_check", "vulnerability_detection"]

    # Known risky patterns in code
    RISKY_PATTERNS = [
        (r'eval\s*\(', "Use of eval() — potential code injection risk"),
        (r'exec\s*\(', "Use of exec() — potential code injection risk"),
        (r'__import__', "Use of __import__ — dynamic import risk"),
        (r'subprocess', "Use of subprocess — command execution risk"),
        (r'os\.system', "Use of os.system — command execution risk"),
        (r'open\s*\(.*["\']w', "File write operation — verify destination"),
        (r'rm\s+-rf', "Destructive file deletion command"),
        (r'requests\.(get|post)\s*\(.*localhost', "Request to localhost — possible SSRF"),
    ]

    def execute(self, goal: str, context=None) -> AgentResult:
        """Audit and assess security risks."""
        result = AgentResult(agent_name=self.name, status="completed")

        try:
            risks_found = []

            # Check for risky patterns in the goal/code
            for pattern, description in self.RISKY_PATTERNS:
                if re.search(pattern, goal, re.IGNORECASE):
                    risks_found.append(description)

            if risks_found:
                risk_report = "⚠️ **Security Risks Detected:**\n"
                for risk in risks_found:
                    risk_report += f"- {risk}\n"
                risk_report += "\nThese operations require explicit user authorization before execution."
                result.response = risk_report
                result.steps.append({"action": "security_audit", "risks_found": len(risks_found), "status": "completed"})
            else:
                # LLM-based security assessment
                result.response = self.llm_router.generate(
                    prompt=(
                        f"You are a security auditor. Assess the following for security risks:\n\n"
                        f"{goal}\n\n"
                        f"Provide a security assessment covering: permissions, input validation, "
                        f"potential risks, and recommendations."
                    ),
                    system_prompt=self.prompt_manager.select_system_prompt("security")
                )
                result.steps.append({"action": "security_audit", "risks_found": 0, "status": "completed"})

            self._save_result(result, context or type("C", (), {"goal": goal, "conversation_id": "", "parent_task_id": None})())

        except Exception as e:
            result.status = "failed"
            result.errors.append(str(e))
            result.response = f"Security agent error: {str(e)}"

        return result
