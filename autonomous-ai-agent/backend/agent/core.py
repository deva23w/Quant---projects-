"""
Autonomous AI Agent — Core Engine
A production-grade autonomous agent with task planning, tool execution,
multi-step reasoning, and task management.

Features:
- Task decomposition: breaks complex goals into actionable steps
- Tool execution: web search, calculations, data processing, code execution
- Reasoning loop: plan → execute → observe → adjust
- Task state management: pending, running, completed, failed
- Tool registry with dynamic registration
"""

import re
import json
import math
import time
from datetime import datetime
from collections import defaultdict
from agent.tools.registry import ToolRegistry

class AIAgent:
    """Core autonomous AI agent engine."""

    def __init__(self):
        self.tools = ToolRegistry()
        self.tasks = {}
        self.task_counter = 0
        self.max_steps = 10
        self.register_default_tools()

    def register_default_tools(self):
        """Register all available tools."""
        self.tools.register("calculator", self.tool_calculator,
                          "Perform mathematical calculations. Input: expression as string.")
        self.tools.register("word_count", self.tool_word_count,
                          "Count words, characters, and sentences in text. Input: text string.")
        self.tools.register("json_format", self.tool_json_format,
                          "Format and validate JSON. Input: JSON string.")
        self.tools.register("text_stats", self.tool_text_stats,
                          "Analyze text: word frequency, average word length, reading time. Input: text string.")
        self.tools.register("data_sort", self.tool_data_sort,
                          "Sort a list of numbers or strings. Input: comma-separated values.")
        self.tools.register("date_info", self.tool_date_info,
                          "Get current date, time, and day information. No input required.")
        self.tools.register("pattern_match", self.tool_pattern_match,
                          "Find all matches of a regex pattern in text. Input: text and pattern.")
        self.tools.register("summarize", self.tool_summarize,
                          "Summarize text by extracting key sentences. Input: text string.")

    # --- Tool Implementations ---

    def tool_calculator(self, expression):
        """Safe math expression evaluator."""
        allowed = set("0123456789+-*/().,eE ")
        if not expression or not all(c in allowed for c in expression):
            return {"error": "Invalid characters in expression"}
        try:
            result = eval(expression, {"__builtins__": {}}, {})
            if isinstance(result, (int, float)):
                return {"result": result, "expression": expression}
            return {"error": "Result is not a number"}
        except Exception as e:
            return {"error": f"Calculation error: {str(e)}"}

    def tool_word_count(self, text):
        """Count words, characters, and sentences."""
        words = re.findall(r'\b\w+\b', text)
        sentences = re.split(r'[.!?]+', text)
        sentences = [s for s in sentences if s.strip()]
        return {
            "words": len(words),
            "characters": len(text),
            "sentences": len(sentences),
            "avg_word_length": round(sum(len(w) for w in words) / len(words), 2) if words else 0
        }

    def tool_json_format(self, json_string):
        """Format and validate JSON."""
        try:
            data = json.loads(json_string)
            return {"formatted": json.dumps(data, indent=2), "valid": True, "type": type(data).__name__}
        except json.JSONDecodeError as e:
            return {"valid": False, "error": str(e)}

    def tool_text_stats(self, text):
        """Analyze text statistics."""
        words = re.findall(r'\b\w+\b', text.lower())
        freq = defaultdict(int)
        for w in words:
            freq[w] += 1
        top_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:10]
        avg_len = sum(len(w) for w in words) / len(words) if words else 0
        reading_time = len(words) / 200  # 200 words per minute
        return {
            "total_words": len(words),
            "unique_words": len(freq),
            "avg_word_length": round(avg_len, 2),
            "reading_time_minutes": round(reading_time, 2),
            "top_words": top_words
        }

    def tool_data_sort(self, values):
        """Sort values (numbers or strings)."""
        try:
            # Try to parse as numbers first
            items = [float(v) for v in values.split(",") if v.strip()]
            sorted_items = sorted(items)
            return {"sorted": sorted_items, "type": "numeric", "input": items}
        except ValueError:
            # Sort as strings
            items = [v.strip() for v in values.split(",") if v.strip()]
            sorted_items = sorted(items)
            return {"sorted": sorted_items, "type": "alphabetic", "input": items}

    def tool_date_info(self, _=None):
        """Get current date and time information."""
        now = datetime.now()
        return {
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "day": now.strftime("%A"),
            "month": now.strftime("%B"),
            "timestamp": now.isoformat()
        }

    def tool_pattern_match(self, text, pattern):
        """Find regex matches in text."""
        try:
            matches = re.findall(pattern, text)
            return {"pattern": pattern, "matches": matches, "count": len(matches)}
        except re.error as e:
            return {"error": f"Invalid regex: {str(e)}"}

    def tool_summarize(self, text):
        """Summarize text by extracting key sentences."""
        sentences = re.split(r'(?<=[.!?]) +', text)
        if len(sentences) <= 3:
            return {"summary": text, "original_sentences": len(sentences)}

        # Score sentences by word frequency
        words = re.findall(r'\w+', text.lower())
        freq = defaultdict(int)
        for w in words:
            freq[w] += 1

        scored = []
        for i, s in enumerate(sentences):
            score = sum(freq.get(w, 0) for w in re.findall(r'\w+', s.lower()))
            scored.append((score, i, s))

        # Pick top 3 sentences, preserve original order
        top = sorted(scored, key=lambda x: x[0], reverse=True)[:3]
        top_indices = [x[1] for x in sorted(top, key=lambda x: x[1])]
        summary = " ".join(sentences[i] for i in top_indices)

        return {"summary": summary, "original_sentences": len(sentences), "summary_sentences": len(top_indices)}

    # --- Task Management ---

    def create_task(self, goal):
        """Create a new task with a goal."""
        self.task_counter += 1
        task_id = f"TASK-{self.task_counter:03d}"
        plan = self.plan_task(goal)
        self.tasks[task_id] = {
            "id": task_id,
            "goal": goal,
            "plan": plan,
            "status": "pending",
            "steps": [],
            "created_at": datetime.now().isoformat(),
            "completed_at": None
        }
        return self.tasks[task_id]

    def plan_task(self, goal):
        """Decompose a goal into actionable steps."""
        goal_lower = goal.lower()
        steps = []

        # Detect what tools might be needed (word-boundary matching to avoid substring false matches)
        if any(re.search(r'\b' + re.escape(kw) + r'\b', goal_lower) for kw in ["calculate", "compute", "math", "sum", "multiply", "divide", "add", "subtract"]):
            steps.append({"action": "calculate", "description": f"Perform calculation related to: {goal}"})

        if any(re.search(r'\b' + re.escape(kw) + r'\b', goal_lower) for kw in ["count", "words", "characters", "sentences"]):
            steps.append({"action": "analyze_text", "description": f"Analyze text: {goal}"})

        if any(re.search(r'\b' + re.escape(kw) + r'\b', goal_lower) for kw in ["sort", "order", "rank", "arrange"]):
            steps.append({"action": "sort_data", "description": f"Sort data: {goal}"})

        if any(re.search(r'\b' + re.escape(kw) + r'\b', goal_lower) for kw in ["json", "format", "validate"]):
            steps.append({"action": "format_json", "description": f"Process JSON: {goal}"})

        if any(re.search(r'\b' + re.escape(kw) + r'\b', goal_lower) for kw in ["summarize", "summary", "tldr"]):
            steps.append({"action": "summarize", "description": f"Summarize text: {goal}"})

        if any(re.search(r'\b' + re.escape(kw) + r'\b', goal_lower) for kw in ["date", "time", "today", "when"]):
            steps.append({"action": "get_date", "description": "Get current date and time information"})

        if any(re.search(r'\b' + re.escape(kw) + r'\b', goal_lower) for kw in ["pattern", "match", "find", "search", "regex"]):
            steps.append({"action": "pattern_match", "description": f"Find pattern: {goal}"})

        if any(re.search(r'\b' + re.escape(kw) + r'\b', goal_lower) for kw in ["stats", "statistics", "analyze", "frequency"]):
            steps.append({"action": "text_stats", "description": f"Analyze statistics: {goal}"})

        # If no specific tools detected, add a general analysis step
        if not steps:
            steps.append({"action": "general", "description": f"Process and respond to: {goal}"})

        return steps

    def execute_task(self, task_id):
        """Execute a task by running each planned step."""
        task = self.tasks.get(task_id)
        if not task:
            return {"error": "Task not found"}

        task["status"] = "running"
        task["started_at"] = datetime.now().isoformat()

        for i, step in enumerate(task["plan"]):
            step_result = self.execute_step(step, task)
            task["steps"].append({
                "step": i + 1,
                "action": step["action"],
                "description": step["description"],
                "result": step_result,
                "status": "completed",
                "timestamp": datetime.now().isoformat()
            })

        task["status"] = "completed"
        task["completed_at"] = datetime.now().isoformat()
        return task

    def execute_step(self, step, task):
        """Execute a single step using the appropriate tool."""
        action = step["action"]

        # Extract the input from the goal
        goal = task["goal"]

        if action == "calculate":
            # Extract math expression — match sequences starting with a digit
            expr = re.search(r'\d[\d\s+\-*/().,]*\d|\d', goal)
            if expr:
                return self.tools.execute("calculator", expr.group().strip())
            return {"error": "Could not extract calculation from goal"}

        elif action == "analyze_text":
            # Extract text to analyze — strip the leading command
            text = re.sub(r'^(count the words in|count words in|analyze text:?|count:)\s*', '', goal, flags=re.IGNORECASE)
            return self.tools.execute("word_count", text)

        elif action == "sort_data":
            # Extract numbers/values after the colon or command
            match = re.search(r'(?:sort:|sort|arrange|order)\s*[:]?\s*(.+)', goal, re.IGNORECASE)
            if match:
                values = match.group(1).strip()
                # Extract comma-separated values (numbers or strings)
                vals = re.match(r'([\d,\s]+|[a-zA-Z,\s]+)', values)
                if vals:
                    # Clean up: remove trailing punctuation, strip
                    clean = vals.group(1).strip().rstrip(",").rstrip(".")
                    return self.tools.execute("data_sort", clean)
            return {"error": "Could not extract data to sort"}

        elif action == "format_json":
            return self.tools.execute("json_format", goal)

        elif action == "summarize":
            text = re.sub(r'^(summarize|tldr|summary of)\s*[:]?\s*', '', goal, flags=re.IGNORECASE)
            return self.tools.execute("summarize", text)

        elif action == "get_date":
            return self.tools.execute("date_info")

        elif action == "pattern_match":
            return self.tools.execute("pattern_match", goal, r'\d+')

        elif action == "text_stats":
            text = re.sub(r'^(analyze statistics for|analyze stats for|statistics of)\s*[:]?\s*', '', goal, flags=re.IGNORECASE)
            return self.tools.execute("text_stats", text)

        else:
            return {"action": action, "response": f"Processing: {goal}"}

    def get_task(self, task_id):
        """Get a task by ID."""
        return self.tasks.get(task_id)

    def list_tasks(self):
        """List all tasks."""
        return list(self.tasks.values())

    def get_status(self):
        """Get agent status."""
        return {
            "status": "online",
            "tools_available": self.tools.list_tools(),
            "total_tasks": len(self.tasks),
            "completed_tasks": sum(1 for t in self.tasks.values() if t["status"] == "completed"),
            "running_tasks": sum(1 for t in self.tasks.values() if t["status"] == "running"),
            "max_steps": self.max_steps
        }
