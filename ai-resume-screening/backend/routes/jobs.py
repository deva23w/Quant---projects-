"""Job routes — CRUD for job postings."""

from flask import Blueprint, request, jsonify
from models.database import get_conn, now

jobs_bp = Blueprint("jobs", __name__)

@jobs_bp.route("", methods=["GET"])
def list_jobs():
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, title, company, location, salary_min, salary_max, status, created_at FROM jobs ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@jobs_bp.route("", methods=["POST"])
def create_job():
    data = request.get_json()
    conn = get_conn()
    cursor = conn.execute(
        "INSERT INTO jobs (title, company, description, required_skills, location, salary_min, salary_max, status, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (data["title"], data["company"], data["description"],
         data.get("required_skills", ""), data.get("location", ""),
         data.get("salary_min"), data.get("salary_max"),
         data.get("status", "Active"), now())
    )
    conn.commit()
    conn.close()
    return jsonify({"id": cursor.lastrowid}), 201

@jobs_bp.route("/<int:jid>", methods=["DELETE"])
def delete_job(jid):
    conn = get_conn()
    conn.execute("DELETE FROM jobs WHERE id=?", (jid,))
    conn.execute("DELETE FROM matches WHERE job_id=?", (jid,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})
