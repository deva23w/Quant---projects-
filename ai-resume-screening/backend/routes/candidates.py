"""Candidate routes — CRUD + resume upload for AI Resume Screening Platform."""

from flask import Blueprint, request, jsonify
from models.database import get_conn, now
from services.scoring import extract_skills

candidates_bp = Blueprint("candidates", __name__)

@candidates_bp.route("", methods=["GET"])
def list_candidates():
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, name, email, phone, skills, experience_years, created_at FROM candidates ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@candidates_bp.route("", methods=["POST"])
def create_candidate():
    data = request.get_json()
    resume_text = data.get("resume_text", "")
    skills = extract_skills(resume_text)

    conn = get_conn()
    cursor = conn.execute(
        "INSERT INTO candidates (name, email, phone, resume_text, resume_file, skills, experience_years, created_at) VALUES (?,?,?,?,?,?,?,?)",
        (data["name"], data.get("email", ""), data.get("phone", ""),
         resume_text, data.get("resume_file", ""), ",".join(skills),
         data.get("experience_years", 0), now())
    )
    conn.commit()
    conn.close()
    return jsonify({"id": cursor.lastrowid, "skills_detected": sorted(skills)}), 201

@candidates_bp.route("/<int:cid>", methods=["GET"])
def get_candidate(cid):
    conn = get_conn()
    row = conn.execute("SELECT * FROM candidates WHERE id=?", (cid,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Not found"}), 404
    d = dict(row)
    d["skills"] = d.get("skills", "").split(",") if d.get("skills") else []
    return jsonify(d)

@candidates_bp.route("/<int:cid>", methods=["DELETE"])
def delete_candidate(cid):
    conn = get_conn()
    conn.execute("DELETE FROM candidates WHERE id=?", (cid,))
    conn.execute("DELETE FROM matches WHERE candidate_id=?", (cid,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})
