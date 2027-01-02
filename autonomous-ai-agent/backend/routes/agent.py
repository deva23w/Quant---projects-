"""REST API routes for the AI Agent."""

from flask import Blueprint, request, jsonify
from agent.core import AIAgent
from models.database import init_db, save_task, get_task, list_tasks

bp = Blueprint("agent", __name__)
agent = AIAgent()

@bp.route("/agent/task", methods=["POST"])
def create_and_execute_task():
    """Create a new task, execute it, and return results."""
    data = request.get_json()
    goal = data.get("goal", "").strip()

    if not goal:
        return jsonify({"error": "Goal is required"}), 400

    task = agent.create_task(goal)
    task = agent.execute_task(task["id"])

    # Persist to database
    save_task(task)

    return jsonify({
        "task_id": task["id"],
        "goal": task["goal"],
        "status": task["status"],
        "plan": task["plan"],
        "steps": task["steps"],
        "created_at": task["created_at"],
        "completed_at": task["completed_at"]
    })

@bp.route("/agent/status", methods=["GET"])
def status():
    """Get agent status and available tools."""
    return jsonify(agent.get_status())

@bp.route("/agent/tasks", methods=["GET"])
def tasks():
    """List all tasks."""
    return jsonify(list_tasks())

@bp.route("/agent/task/<task_id>", methods=["GET"])
def task_detail(task_id):
    """Get a specific task."""
    task = get_task(task_id)
    if not task:
        return jsonify({"error": "Task not found"}), 404
    return jsonify(task)

@bp.route("/agent/tools", methods=["GET"])
def tools():
    """List all available tools."""
    return jsonify(agent.tools.list_tools())

@bp.route("/agent/tools/execute", methods=["POST"])
def execute_tool():
    """Execute a specific tool directly."""
    data = request.get_json()
    tool_name = data.get("tool")
    tool_input = data.get("input", "")

    if not tool_name:
        return jsonify({"error": "Tool name is required"}), 400

    result = agent.tools.execute(tool_name, tool_input)
    return jsonify({"tool": tool_name, "result": result})
