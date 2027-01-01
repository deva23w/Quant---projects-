"""Match routes — AI scoring and candidate ranking against jobs."""

from flask import Blueprint, request, jsonify
from models.database import get_conn, now
from services.scoring import score_match, rank_candidates

matches_bp = Blueprint("matches", __name__)

@matches_bp.route("/score", methods=["POST"])
def score_single():
    """Score one candidate against one job on the fly."""
    data = request.get_json()
    result = score_match(
        data["resume_text"],
        data["job_description"],
        data.get("required_skills", [])
    )
    return jsonify(result)

@matches_bp.route("/job/<int:job_id>/rank", methods=["POST"])
def rank_for_job(job_id):
    """Rank all candidates against a specific job."""
    conn = get_conn()
    job = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    if not job:
        conn.close()
        return jsonify({"error": "Job not found"}), 404

    job_dict = dict(job)
    required = job_dict.get("required_skills", "").split(",") if job_dict.get("required_skills") else None
    required = [s.strip() for s in required if s.strip()] if required else None

    candidates = conn.execute(
        "SELECT id, name, resume_text FROM candidates"
    ).fetchall()
    conn.close()

    ranked = rank_candidates([dict(c) for c in candidates], job_dict["description"], required)
    return jsonify({"job_id": job_id, "job_title": job_dict["title"], "ranked_candidates": ranked})

@matches_bp.route("/job/<int:job_id>/save", methods=["POST"])
def save_match(job_id):
    """Save match results to database."""
    data = request.get_json()
    conn = get_conn()
    for candidate in data["candidates"]:
        conn.execute(
            "INSERT OR REPLACE INTO matches (candidate_id, job_id, score, skills_matched, skills_missing, strengths, weaknesses, recommendation, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (candidate["candidate_id"], job_id, candidate["score"],
             ",".join(candidate["skills_matched"]),
             ",".join(candidate["skills_missing"]),
             ",".join(candidate["strengths"]),
             ",".join(candidate["weaknesses"]),
             candidate["recommendation"], now())
        )
    conn.commit()
    conn.close()
    return jsonify({"saved": len(data["candidates"])})

@matches_bp.route("/job/<int:job_id>", methods=["GET"])
def get_saved_matches(job_id):
    """Get saved match results for a job."""
    conn = get_conn()
    rows = conn.execute(
        "SELECT m.*, c.name as candidate_name FROM matches m JOIN candidates c ON m.candidate_id = c.id WHERE m.job_id=? ORDER BY m.score DESC",
        (job_id,)
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])
