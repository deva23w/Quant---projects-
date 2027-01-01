"""
AI Resume Screening Platform — Backend API
A production-grade REST API for uploading resumes and job descriptions,
scoring matches, and managing candidate pipelines.

Architecture:
    routes/       — API endpoint handlers
    services/     — Business logic (scoring, parsing, matching)
    models/       — Data access layer (SQLite)
    utils/        — Helpers (text extraction, file handling)

Run: python app.py  →  http://localhost:5000
"""

import os
from flask import Flask
from flask_cors import CORS

from routes.candidates import candidates_bp
from routes.jobs import jobs_bp
from routes.matches import matches_bp

def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-in-production")
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB upload limit

    CORS(app)

    app.register_blueprint(candidates_bp, url_prefix="/api/candidates")
    app.register_blueprint(jobs_bp, url_prefix="/api/jobs")
    app.register_blueprint(matches_bp, url_prefix="/api/matches")

    @app.route("/")
    def health():
        return {"status": "ok", "service": "ai-resume-screening"}

    @app.errorhandler(413)
    def too_large(e):
        return {"error": "File too large. Max 16MB."}, 413

    return app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
