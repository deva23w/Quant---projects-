"""Tool registry for the AI Agent — dynamic tool registration and execution."""

class ToolRegistry:
    """Manages available tools and their execution."""

    def __init__(self):
        self.tools = {}

    def register(self, name, func, description=""):
        """Register a tool."""
        self.tools[name] = {
            "name": name,
            "func": func,
            "description": description
        }

    def execute(self, name, *args):
        """Execute a registered tool."""
        tool = self.tools.get(name)
        if not tool:
            return {"error": f"Tool '{name}' not found"}
        try:
            return tool["func"](*args)
        except Exception as e:
            return {"error": f"Tool execution failed: {str(e)}"}

    def list_tools(self):
        """List all registered tools with their descriptions."""
        return [{"name": t["name"], "description": t["description"]} for t in self.tools.values()]

    def get_tool(self, name):
        """Get tool metadata."""
        tool = self.tools.get(name)
        if tool:
            return {"name": tool["name"], "description": tool["description"]}
        return None
