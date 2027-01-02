"""REST API routes for the AI Chatbot."""

from flask import Blueprint, request, jsonify
from engine.conversation import ConversationEngine
from models.database import get_conn, create_session, update_session, now

bp = Blueprint("chat", __name__)
engine = ConversationEngine()

@bp.route("/chat", methods=["POST"])
def chat():
    """Send a message to the chatbot and get a response."""
    data = request.get_json()
    message = data.get("message", "").strip()
    session_id = data.get("session_id")

    if not message:
        return jsonify({"error": "Message is required"}), 400

    # Create session if none provided
    if not session_id:
        session_id = create_session()

    # Get conversation history for context
    history = engine.get_conversation_history(session_id, limit=10)
    history_data = [{"text": h["user"]} for h in history[-5:]]

    # Generate response
    response = engine.generate_response(message, history_data)

    # Save conversation
    engine.save_conversation(session_id, message, response)
    update_session(session_id)

    return jsonify({
        "response": response,
        "session_id": session_id,
        "intent": engine.detect_intent(message)[0],
        "timestamp": now()
    })

@bp.route("/history", methods=["GET"])
def history():
    """Get conversation history for a session."""
    session_id = request.args.get("session_id")
    if not session_id:
        return jsonify({"error": "session_id is required"}), 400

    conn = get_conn()
    rows = conn.execute(
        "SELECT user_message, bot_response, created_at FROM conversations "
        "WHERE session_id=? ORDER BY created_at ASC",
        (session_id,)
    ).fetchall()
    conn.close()

    return jsonify([{"user": r[0], "bot": r[1], "time": r[2]} for r in rows])

@bp.route("/session", methods=["POST"])
def new_session():
    """Create a new conversation session."""
    session_id = create_session()
    return jsonify({"session_id": session_id})

@bp.route("/stats", methods=["GET"])
def stats():
    """Get chatbot statistics."""
    conn = get_conn()
    total_conversations = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
    total_sessions = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    conn.close()
    return jsonify({
        "total_conversations": total_conversations,
        "total_sessions": total_sessions,
        "knowledge_topics": len(engine.knowledge_base),
        "intent_types": len(engine.intents),
        "context_window": engine.context_window
    })
