"""
Autonomous AI Agent — Flask Application
A production-grade autonomous AI agent with task planning, tool execution,
multi-step reasoning, and a control panel UI.

Run: python app.py  →  http://localhost:5001
"""

import os
from flask import Flask, render_template
from flask_cors import CORS

from routes.agent import bp as agent_bp
from models.database import init_db

app = Flask(__name__, template_folder="../frontend/templates", static_folder="../frontend/static")
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "agent-dev-secret")
CORS(app)

app.register_blueprint(agent_bp, url_prefix="/api")

@app.route("/")
def index():
    return render_template("index.html")

if __name__ == "__main__":
    init_db()
    print("=" * 60)
    print("AUTONOMOUS AI AGENT")
    print("=" * 60)
    print("Control Panel:  http://localhost:5001")
    print("API:            http://localhost:5001/api/agent/task")
    print("Status:         http://localhost:5001/api/agent/status")
    print("Tools:          http://localhost:5001/api/agent/tools")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5001, debug=True)
