/* Advanced AI Chatbot — Frontend JS */
const API = "/api";
let sessionId = localStorage.getItem("chatbot_session") || null;

async function sendMessage() {
    const input = document.getElementById("message-input");
    const message = input.value.trim();
    if (!message) return;

    // Clear input
    input.value = "";
    input.disabled = true;

    // Add user message
    addMessage(message, "user");

    // Show typing indicator
    const typingId = addTypingIndicator();

    try {
        const res = await fetch(`${API}/chat`, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({message, session_id: sessionId})
        }).then(r => r.json());

        if (res.session_id) {
            sessionId = res.session_id;
            localStorage.setItem("chatbot_session", sessionId);
        }

        removeTypingIndicator(typingId);
        addMessage(res.response, "bot");
    } catch (e) {
        removeTypingIndicator(typingId);
        addMessage("Sorry, I encountered an error. Please try again.", "bot");
    }

    input.disabled = false;
    input.focus();
}

function sendQuick(text) {
    document.getElementById("message-input").value = text;
    sendMessage();
}

function handleKey(event) {
    if (event.key === "Enter") sendMessage();
}

function addMessage(text, type) {
    const messages = document.getElementById("messages");
    const div = document.createElement("div");
    div.className = `message ${type}-message`;
    div.innerHTML = `
        <div class="message-avatar">${type === "bot" ? "🤖" : "👤"}</div>
        <div class="message-bubble">${escapeHtml(text)}</div>
    `;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
}

function addTypingIndicator() {
    const messages = document.getElementById("messages");
    const div = document.createElement("div");
    div.className = "message bot-message";
    div.id = "typing-indicator";
    div.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-bubble"><span class="typing"><span></span><span></span><span></span></span></div>
    `;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
    return div.id;
}

function removeTypingIndicator(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

// Focus input on load
document.getElementById("message-input").focus();
