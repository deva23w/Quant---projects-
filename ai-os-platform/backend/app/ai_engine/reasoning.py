"""Multi-step Reasoning Engine — task decomposition and reasoning chains."""

import re
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class ReasoningStep:
    """A single step in a reasoning chain."""
    step: int
    action: str
    description: str
    tool: str = None
    input: str = ""
    expected_output: str = ""
    status: str = "pending"  # pending, executing, completed, failed
    result: str = ""

@dataclass
class ReasoningChain:
    """A complete reasoning chain for a task."""
    goal: str
    steps: list = field(default_factory=list)
    status: str = "planning"  # planning, executing, completed, failed

    def add_step(self, action: str, description: str, tool: str = None,
                 input_data: str = "", expected: str = "") -> ReasoningStep:
        step = ReasoningStep(
            step=len(self.steps) + 1,
            action=action,
            description=description,
            tool=tool,
            input=input_data,
            expected_output=expected
        )
        self.steps.append(step)
        return step

class ReasoningEngine:
    """Multi-step reasoning and task decomposition engine."""

    TOOL_PATTERNS = [
        # (pattern, tool, action)
        (r'\bcalculate\b|\bcompute\b|\bmath\b|\bsum\b|\bmultiply\b|\bdivide\b|\badd\b|\bsubtract\b',
         "calculator", "calculate"),
        (r'\bcount\b.*\bwords\b|\bword count\b|\bcharacters\b|\bsentences\b',
         "word_count", "analyze_text"),
        (r'\bsort\b|\border\b|\brank\b|\barrange\b',
         "data_sort", "sort_data"),
        (r'\bjson\b|\bformat\b|\bvalidate\b.*json',
         "json_format", "format_json"),
        (r'\bsummarize\b|\bsummary\b|\btldr\b',
         "summarize", "summarize"),
        (r'\bdate\b|\btime\b|\btoday\b|\bwhen\b',
         "date_info", "get_date"),
        (r'\bpattern\b|\bmatch\b|\bfind\b|\bsearch\b|\bregex\b',
         "pattern_match", "pattern_match"),
        (r'\bstats\b|\bstatistics\b|\banalyze\b|\bfrequency\b',
         "text_stats", "text_stats"),
        (r'\bcode\b|\bprogram\b|\bscript\b|\bimplement\b|\bfunction\b',
         "python_exec", "code_execution"),
        (r'\bsearch\b.*web|\bweb\b.*\bsearch\b|\blook up\b|\bgoogle\b',
         "web_search", "web_research"),
    ]

    def decompose_goal(self, goal: str) -> ReasoningChain:
        """Decompose a goal into a reasoning chain with actionable steps."""
        chain = ReasoningChain(goal=goal)
        text_lower = goal.lower()

        # Check for multiple tool requirements
        detected_tools = []
        for pattern, tool, action in self.TOOL_PATTERNS:
            if re.search(pattern, text_lower):
                detected_tools.append((tool, action))

        if detected_tools:
            for tool, action in detected_tools:
                chain.add_step(
                    action=action,
                    description=f"Use {tool} to process: {goal}",
                    tool=tool,
                    input_data=goal,
                    expected=f"Result from {tool}"
                )
        else:
            # General reasoning — break into research + respond
            chain.add_step(
                action="research",
                description=f"Analyze and research: {goal}",
                tool=None,
                expected="Comprehension of the goal"
            )
            chain.add_step(
                action="respond",
                description="Generate a comprehensive response based on analysis",
                tool=None,
                expected="Final response to user"
            )

        return chain

    def validate_step(self, step: ReasoningStep) -> bool:
        """Validate a reasoning step."""
        return bool(step.action) and bool(step.description)

    def should_retry(self, step: ReasoningStep, attempt: int = 1, max_retries: int = 2) -> bool:
        """Determine if a step should be retried."""
        return attempt < max_retries and step.status == "failed"

    def assess_complexity(self, goal: str) -> str:
        """Assess task complexity: simple, moderate, complex."""
        word_count = len(goal.split())
        tool_matches = sum(1 for pattern, _, _ in self.TOOL_PATTERNS
                          if re.search(pattern, goal.lower()))

        if word_count > 30 or tool_matches >= 2:
            return "complex"
        elif word_count > 10 or tool_matches >= 1:
            return "moderate"
        return "simple"
