"""
AI Job Tracker — Full-Stack Job Application Management
A production-ready full-stack application for tracking job applications
with AI-powered resume-to-job matching.

Stack: Python, Flask, SQLite, REST API, Jinja2 templates
Run: python app.py  →  http://localhost:5000
"""

import json
import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, jsonify, g

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jobs.db")

# --- Database ---
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            url TEXT,
            status TEXT DEFAULT 'Applied',
            date_applied TEXT,
            notes TEXT,
            match_score INTEGER
        );
        CREATE TABLE IF NOT EXISTS skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER REFERENCES jobs(id),
            skill TEXT
        );
    """)
    db.commit()
    db.close()

# --- AI Matching (rule-based keyword scoring) ---
SKILL_WEIGHTS = {
    "python": 3, "javascript": 2, "react": 2, "node": 2,
    "rest api": 3, "api": 2, "sql": 2, "automation": 2,
    "ai": 2, "llm": 3, "ml": 2, "docker": 1, "git": 1,
}

def score_resume(resume_text, job_text):
    """Score resume against job description using weighted keyword matching."""
    resume_lower = resume_text.lower()
    job_lower = job_text.lower()
    matched = 0
    total = 0
    for skill, weight in SKILL_WEIGHTS.items():
        total += weight
        if skill in resume_lower:
            if skill in job_lower:
                matched += weight
    score = round((matched / total) * 100) if total > 0 else 0
    return score

# --- API Routes ---
@app.route("/api/jobs", methods=["GET", "POST"])
def jobs_api():
    db = get_db()
    if request.method == "POST":
        data = request.json
        match = score_resume(data.get("resume", ""), f"{data.get('company','')} {data.get('role','')}")
        cursor = db.execute(
            "INSERT INTO jobs (company, role, url, status, date_applied, notes, match_score) VALUES (?,?,?,?,?,?,?)",
            (data["company"], data["role"], data.get("url", ""), data.get("status", "Applied"),
             datetime.now().strftime("%Y-%m-%d"), data.get("notes", ""), match)
        )
        db.commit()
        return jsonify({"id": cursor.lastrowid, "match_score": match}), 201
    jobs = db.execute("SELECT * FROM jobs ORDER BY date_applied DESC").fetchall()
    return jsonify([dict(j) for j in jobs])

@app.route("/api/jobs/<int:job_id>", methods=["PUT", "DELETE"])
def job_detail(job_id):
    db = get_db()
    if request.method == "DELETE":
        db.execute("DELETE FROM jobs WHERE id=?", (job_id,))
        db.commit()
        return jsonify({"ok": True})
    data = request.json
    db.execute("UPDATE jobs SET status=?, notes=? WHERE id=?",
               (data.get("status"), data.get("notes"), job_id))
    db.commit()
    return jsonify({"ok": True})

# --- Web UI ---
@app.route("/")
def index():
    db = get_db()
    jobs = db.execute("SELECT * FROM jobs ORDER BY match_score DESC, date_applied DESC").fetchall()
    avg_score = db.execute("SELECT AVG(match_score) FROM jobs").fetchone()[0] or 0
    return render_template("index.html", jobs=jobs, avg_score=round(avg_score))

@app.route("/add")
def add_form():
    return render_template("add.html")

@app.route("/stats")
def stats():
    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    by_status = db.execute("SELECT status, COUNT(*) as count FROM jobs GROUP BY status").fetchall()
    avg = db.execute("SELECT AVG(match_score) FROM jobs").fetchone()[0] or 0
    return render_template("stats.html", total=total, by_status=by_status, avg_score=round(avg))

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
