"""
Advanced AI Chatbot — Flask Application
A production-grade AI chatbot with multi-turn conversation, intent recognition,
knowledge base, context memory, and a full chat UI.

Run: python app.py  →  http://localhost:5000
"""

import os
from flask import Flask, render_template
from flask_cors import CORS

from routes.chat import bp as chat_bp
from models.database import init_db

app = Flask(__name__, template_folder="../frontend/templates", static_folder="../frontend/static")
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "chatbot-dev-secret")
CORS(app)

app.register_blueprint(chat_bp, url_prefix="/api")

@app.route("/")
def index():
    return render_template("index.html")

if __name__ == "__main__":
    init_db()
    print("=" * 60)
    print("ADVANCED AI CHATBOT")
    print("=" * 60)
    print("Chat UI:    http://localhost:5002")
    print("API:        http://localhost:5002/api/chat")
    print("Stats:      http://localhost:5002/api/stats")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5002, debug=True)
