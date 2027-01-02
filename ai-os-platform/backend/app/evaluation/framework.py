"""Evaluation Framework — quality assessment, hallucination detection, and feedback."""

import json
import re
from app.models.database import get_conn, save, query_one, gen_id, now

class EvaluationFramework:
    """Evaluates response quality, detects hallucinations, collects feedback."""

    # Patterns that suggest potential hallucination (unverifiable claims)
    HALLUCINATION_PATTERNS = [
        r"\bI (?:believe|think|guess|assume) that\b",
        r"\bIt (?:seems|appears|might be) that\b",
        r"\b(?:probably|possibly|likely)\b",
        r"\bI (?:would say|guess)\b",
        r"\bunfortunately I (?:cannot|can't)\b",
    ]

    def evaluate_response(self, conversation_id: str, response: str,
                          evidence: list = None) -> dict:
        """Evaluate a response for quality, hallucinations, and factual accuracy."""
        result = {
            "quality_score": 7.0,
            "hallucination_flag": 0,
            "factual_check": "",
            "issues": [],
            "strengths": []
        }

        # Check for hallucination indicators
        response_lower = response.lower()
        hallucination_count = 0
        for pattern in self.HALLUCINATION_PATTERNS:
            matches = re.findall(pattern, response_lower, re.IGNORECASE)
            hallucination_count += len(matches)

        if hallucination_count > 0:
            result["hallucination_flag"] = 1
            result["issues"].append(f"Potential hallucination indicators detected: {hallucination_count}")

        # Check response completeness
        if len(response) < 20:
            result["issues"].append("Response is very short")
            result["quality_score"] -= 2
        elif len(response) > 2000:
            result["issues"].append("Response is very long")
            result["quality_score"] -= 1
        else:
            result["strengths"].append("Response length is appropriate")

        # Check for structured content
        if any(marker in response for marker in ["**", "##", "-", "1.", "2."]):
            result["strengths"].append("Response has structured formatting")
            result["quality_score"] += 1

        # Check evidence alignment
        if evidence:
            evidence_text = " ".join(evidence).lower()
            response_keywords = set(re.findall(r'\b\w{4,}\b', response_lower))
            evidence_keywords = set(re.findall(r'\b\w{4,}\b', evidence_text))
            overlap = len(response_keywords & evidence_keywords)

            if overlap < 3:
                result["issues"].append("Low keyword overlap with evidence sources")
                result["quality_score"] -= 2
                result["factual_check"] = "Potential misalignment with evidence"
            else:
                result["strengths"].append("Good alignment with evidence sources")
                result["quality_score"] += 1
                result["factual_check"] = "Aligned with retrieved evidence"
        else:
            result["factual_check"] = "No evidence provided for verification"

        # Clamp score
        result["quality_score"] = max(0.0, min(10.0, result["quality_score"]))

        # Save evaluation
        conn = get_conn()
        save(conn, "evaluations", {
            "id": gen_id(),
            "conversation_id": conversation_id,
            "response_id": "",
            "quality_score": result["quality_score"],
            "hallucination_flag": result["hallucination_flag"],
            "factual_check": result["factual_check"],
            "user_feedback": None,
            "model_compare": "",
            "created_at": now()
        })
        conn.close()

        return result

    def record_feedback(self, evaluation_id: str, rating: int, comments: str = "") -> bool:
        """Record user feedback on an evaluation."""
        conn = get_conn()
        conn.execute(
            "UPDATE evaluations SET user_feedback=? WHERE id=?",
            (rating, evaluation_id)
        )
        conn.commit()
        conn.close()
        return True

    def get_evaluations(self, conversation_id: str = None, limit: int = 50) -> list:
        """Get evaluation records."""
        conn = get_conn()
        if conversation_id:
            rows = conn.execute(
                "SELECT * FROM evaluations WHERE conversation_id=? ORDER BY created_at DESC LIMIT ?",
                (conversation_id, limit)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM evaluations ORDER BY created_at DESC LIMIT ?",
                (limit,)
            ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def get_stats(self) -> dict:
        """Get evaluation statistics."""
        conn = get_conn()
        total = conn.execute("SELECT COUNT(*) FROM evaluations").fetchone()[0]
        avg_quality = conn.execute("SELECT AVG(quality_score) FROM evaluations").fetchone()[0] or 0
        hallucinations = conn.execute(
            "SELECT COUNT(*) FROM evaluations WHERE hallucination_flag=1"
        ).fetchone()[0]
        conn.close()

        return {
            "total_evaluations": total,
            "average_quality": round(avg_quality, 2),
            "hallucination_rate": round(hallucinations / total * 100, 1) if total > 0 else 0,
            "hallucinations_detected": hallucinations
        }

    def compare_models(self, model_a: str, response_a: str,
                       model_b: str, response_b: str) -> dict:
        """Compare two model responses."""
        return {
            "model_a": model_a,
            "model_b": model_b,
            "response_a_length": len(response_a),
            "response_b_length": len(response_b),
            "response_a_structure": "structured" if any(m in response_a for m in ["**", "##", "-"]) else "plain",
            "response_b_structure": "structured" if any(m in response_b for m in ["**", "##", "-"]) else "plain",
            "recommendation": model_a if len(response_a) > len(response_b) else model_b
        }
