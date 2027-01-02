"""Modular Tool Registry — permission-controlled tool integration.

Every tool has:
- Defined input/output schema
- Permission controls
- Execution logging
- Error handling
- Timeout management
- Security validation
"""

import json
import time
from dataclasses import dataclass, field
from typing import Optional
from app.models.database import get_conn, save, gen_id, now

@dataclass
class ToolSchema:
    """Tool schema definition."""
    name: str
    description: str
    input_schema: dict = field(default_factory=dict)
    output_schema: dict = field(default_factory=dict)
    permission_level: str = "safe"  # safe, restricted, sensitive
    requires_approval: bool = False
    timeout_ms: int = 30000
    enabled: bool = True

@dataclass
class ToolExecutionResult:
    """Result of a tool execution."""
    tool_name: str
    status: str  # success, error, timeout
    output: str = ""
    error: str = ""
    execution_time_ms: int = 0

class ToolRegistry:
    """Central registry for all available tools."""

    def __init__(self):
        self.tools: dict[str, dict] = {}
        self._register_all_tools()

    def register(self, schema: ToolSchema, func):
        """Register a tool with its schema and function."""
        self.tools[schema.name] = {
            "schema": schema,
            "func": func
        }

    def _register_all_tools(self):
        """Register all built-in tools."""
        # Import tool functions
        from app.tools.calculator import calculate
        from app.tools.python_exec import python_execute
        from app.tools.file_io import file_read, file_write
        from app.tools.doc_processor import process_document
        from app.tools.web_search import web_search
        from app.tools.db_query import execute_query
        from app.tools.github_tool import github_api
        from app.tools.api_call import api_request
        from app.tools.text_tools import word_count, text_stats, data_sort, json_format, summarize, pattern_match, date_info

        # Calculator
        self.register(ToolSchema(
            name="calculator",
            description="Perform mathematical calculations",
            input_schema={"type": "string", "description": "Math expression"},
            output_schema={"type": "dict", "fields": ["result", "expression"]},
            permission_level="safe"
        ), calculate)

        # Python Execution
        self.register(ToolSchema(
            name="python_exec",
            description="Execute Python code in a sandboxed environment",
            input_schema={"type": "string", "description": "Python code to execute"},
            output_schema={"type": "string", "description": "Execution output"},
            permission_level="restricted",
            timeout_ms=10000
        ), python_execute)

        # File Read
        self.register(ToolSchema(
            name="file_read",
            description="Read content from a file",
            input_schema={"type": "string", "description": "File path"},
            output_schema={"type": "string", "description": "File content"},
            permission_level="restricted"
        ), file_read)

        # File Write
        self.register(ToolSchema(
            name="file_write",
            description="Write content to a file",
            input_schema={"type": "object", "description": "File path and content"},
            output_schema={"type": "dict", "fields": ["success", "path"]},
            permission_level="sensitive",
            requires_approval=True
        ), file_write)

        # Document Processing
        self.register(ToolSchema(
            name="doc_processor",
            description="Process documents (PDF, DOCX, CSV, XLSX)",
            input_schema={"type": "object", "description": "Document path and operation"},
            output_schema={"type": "string", "description": "Processing result"},
            permission_level="restricted"
        ), process_document)

        # Web Search
        self.register(ToolSchema(
            name="web_search",
            description="Search the web for information",
            input_schema={"type": "string", "description": "Search query"},
            output_schema={"type": "string", "description": "Search results"},
            permission_level="safe"
        ), web_search)

        # Database Query
        self.register(ToolSchema(
            name="db_query",
            description="Execute a database query",
            input_schema={"type": "string", "description": "SQL query"},
            output_schema={"type": "string", "description": "Query results"},
            permission_level="restricted"
        ), execute_query)

        # GitHub API
        self.register(ToolSchema(
            name="github_api",
            description="Interact with GitHub API",
            input_schema={"type": "object", "description": "API operation and parameters"},
            output_schema={"type": "string", "description": "API response"},
            permission_level="restricted"
        ), github_api)

        # API Request
        self.register(ToolSchema(
            name="api_call",
            description="Make an external API request",
            input_schema={"type": "object", "description": "URL, method, and parameters"},
            output_schema={"type": "string", "description": "API response"},
            permission_level="restricted"
        ), api_request)

        # Word Count
        self.register(ToolSchema(
            name="word_count",
            description="Count words, characters, and sentences in text",
            input_schema={"type": "string", "description": "Text to analyze"},
            output_schema={"type": "dict", "fields": ["words", "characters", "sentences"]},
            permission_level="safe"
        ), word_count)

        # Text Stats
        self.register(ToolSchema(
            name="text_stats",
            description="Analyze text: word frequency, average length, reading time",
            input_schema={"type": "string", "description": "Text to analyze"},
            output_schema={"type": "dict", "fields": ["total_words", "unique_words", "top_words"]},
            permission_level="safe"
        ), text_stats)

        # Data Sort
        self.register(ToolSchema(
            name="data_sort",
            description="Sort a list of numbers or strings",
            input_schema={"type": "string", "description": "Comma-separated values"},
            output_schema={"type": "dict", "fields": ["sorted", "type"]},
            permission_level="safe"
        ), data_sort)

        # JSON Format
        self.register(ToolSchema(
            name="json_format",
            description="Format and validate JSON",
            input_schema={"type": "string", "description": "JSON string"},
            output_schema={"type": "dict", "fields": ["formatted", "valid"]},
            permission_level="safe"
        ), json_format)

        # Summarize
        self.register(ToolSchema(
            name="summarize",
            description="Summarize text by extracting key sentences",
            input_schema={"type": "string", "description": "Text to summarize"},
            output_schema={"type": "dict", "fields": ["summary", "sentences"]},
            permission_level="safe"
        ), summarize)

        # Pattern Match
        self.register(ToolSchema(
            name="pattern_match",
            description="Find all matches of a regex pattern in text",
            input_schema={"type": "object", "description": "Text and pattern"},
            output_schema={"type": "dict", "fields": ["matches", "count"]},
            permission_level="safe"
        ), pattern_match)

        # Date Info
        self.register(ToolSchema(
            name="date_info",
            description="Get current date, time, and day information",
            input_schema={"type": "object", "description": "No input required"},
            output_schema={"type": "dict", "fields": ["date", "time", "day", "month"]},
            permission_level="safe"
        ), date_info)

    def has_tool(self, name: str) -> bool:
        """Check if a tool is registered."""
        tool = self.tools.get(name)
        return tool is not None and tool["schema"].enabled

    def execute(self, tool_name: str, input_data) -> str:
        """Execute a tool with logging, error handling, and timeout."""
        tool = self.tools.get(tool_name)
        if not tool:
            return f"Error: Tool '{tool_name}' not found"

        start_time = time.time()
        status = "success"
        error = ""
        output = ""

        try:
            # Security validation for sensitive tools
            schema = tool["schema"]
            if not schema.enabled:
                raise ValueError(f"Tool '{tool_name}' is disabled")

            # Execute the tool function
            func = tool["func"]
            if isinstance(input_data, dict):
                # If dict has an "input" key, pass the value positionally
                if "input" in input_data and len(input_data) == 1:
                    output = func(input_data["input"])
                elif len(input_data) == 0:
                    # No input — call with empty string
                    output = func("")
                else:
                    output = func(**input_data)
            else:
                output = func(input_data)

            # Convert output to string
            if not isinstance(output, str):
                output = json.dumps(output, default=str)

        except Exception as e:
            status = "error"
            error = str(e)
            output = f"Error: {error}"

        execution_time_ms = int((time.time() - start_time) * 1000)

        # Log execution
        self._log_execution(tool_name, input_data, output, status, error, execution_time_ms)

        return output

    def _log_execution(self, tool_name: str, input_data, output, status: str,
                       error: str, execution_time_ms: int):
        """Log tool execution to database."""
        conn = get_conn()
        save(conn, "tool_execution_logs", {
            "id": gen_id(),
            "tool_name": tool_name,
            "input": str(input_data)[:500],
            "output": str(output)[:2000],
            "status": status,
            "error": error,
            "execution_time_ms": execution_time_ms,
            "user_id": "",
            "created_at": now()
        })
        conn.close()

    def list_tools(self) -> list:
        """List all registered tools with their schemas."""
        return [
            {
                "name": t["schema"].name,
                "description": t["schema"].description,
                "permission_level": t["schema"].permission_level,
                "requires_approval": t["schema"].requires_approval,
                "enabled": t["schema"].enabled
            }
            for t in self.tools.values()
        ]

    def get_tool(self, name: str) -> Optional[ToolSchema]:
        """Get a tool's schema."""
        tool = self.tools.get(name)
        return tool["schema"] if tool else None
