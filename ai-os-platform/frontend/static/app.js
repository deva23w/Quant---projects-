/* AI OS Platform — Frontend JavaScript */
const API = "http://localhost:8000/api";
let currentConversationId = localStorage.getItem("ai_os_conversation") || null;
let currentAgentMode = "executive";

// --- View Navigation ---
function switchView(name) {
    document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
    document.querySelectorAll(".nav-item").forEach(n => n.classList.remove("active"));
    document.getElementById("view-" + name).classList.add("active");
    event.currentTarget.classList.add("active");

    if (name === "agents") loadAgents();
    if (name === "tools") loadTools();
    if (name === "memory") loadMemory();
    if (name === "tasks") loadTasks();
}

function updateMode() {
    currentAgentMode = document.getElementById("agent-mode-select").value;
}

function toggleTheme() {
    const html = document.documentElement;
    const current = html.getAttribute("data-theme");
    html.setAttribute("data-theme", current === "dark" ? "light" : "dark");
}

// --- Chat ---
async function sendMessage() {
    const input = document.getElementById("message-input");
    const message = input.value.trim();
    if (!message) return;

    input.value = "";
    input.disabled = true;
    document.getElementById("send-btn").disabled = true;

    addMessage(message, "user");
    addTypingIndicator();

    try {
        const res = await fetch(`${API}/chat`, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                message: message,
                conversation_id: currentConversationId,
                user_id: "default",
                agent_mode: currentAgentMode
            })
        }).then(r => r.json());

        if (res.conversation_id) {
            currentConversationId = res.conversation_id;
            localStorage.setItem("ai_os_conversation", currentConversationId);
        }

        removeTypingIndicator();
        addMessage(res.response, "bot", res);
    } catch (e) {
        removeTypingIndicator();
        addMessage("Error: " + e.message, "bot");
    }

    input.disabled = false;
    document.getElementById("send-btn").disabled = false;
    input.focus();
}

function quickAsk(text) {
    document.getElementById("message-input").value = text;
    sendMessage();
}

function handleKey(event) {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

function addMessage(text, type, data = null) {
    const messages = document.getElementById("messages");
    const div = document.createElement("div");
    div.className = `message ${type}-message`;
    let info = "";
    if (data && data.agents_used) {
        info = `Agents: ${data.agents_used.join(", ")} · ${data.duration_ms}ms`;
    }
    div.innerHTML = `
        <div class="msg-avatar">${type === "bot" ? "🤖" : "👤"}</div>
        <div>
            <div class="msg-bubble">${escapeHtml(text)}</div>
            ${info ? `<div class="message-info">${info}</div>` : ""}
        </div>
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
        <div class="msg-avatar">🤖</div>
        <div class="msg-bubble">Processing...</div>
    `;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
}

function removeTypingIndicator() {
    const el = document.getElementById("typing-indicator");
    if (el) el.remove();
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

// --- Agents ---
async function loadAgents() {
    const agents = await fetch(`${API}/agents`).then(r => r.json());
    const grid = document.getElementById("agents-grid");
    const icons = {executive:"👔", planning:"📋", research:"🔍", coding:"💻", data_analyst:"📊",
                   browser:"🌐", memory:"🧠", qa:"✅", security:"🔒", creative:"🎨"};
    grid.innerHTML = agents.agents.map(a => `
        <div class="agent-card">
            <div class="agent-card-header">
                <div class="agent-card-icon">${icons[a.name] || "🤖"}</div>
                <div class="agent-card-name">${a.name}</div>
            </div>
            <div class="agent-card-desc">${a.description}</div>
            <div class="agent-caps">${a.capabilities.map(c => `<span class="cap-tag">${c}</span>`).join("")}</div>
        </div>
    `).join("");
}

// --- Tools ---
async function loadTools() {
    const tools = await fetch(`${API}/tools`).then(r => r.json());
    const grid = document.getElementById("tools-grid");
    grid.innerHTML = tools.tools.map(t => `
        <div class="tool-card">
            <div class="tool-card-name">${t.name}</div>
            <div class="tool-card-desc">${t.description}</div>
            <div class="tool-card-meta">
                <span class="tool-perm perm-${t.permission_level}">${t.permission_level}</span>
                ${t.requires_approval ? '<span class="tool-perm perm-sensitive">approval</span>' : ''}
            </div>
        </div>
    `).join("");

    // Populate tool select
    const select = document.getElementById("tool-select");
    select.innerHTML = tools.tools.map(t => `<option value="${t.name}">${t.name}</option>`).join("");
    updateToolInput();
}

function updateToolInput() {
    const tool = document.getElementById("tool-select").value;
    const input = document.getElementById("tool-input");
    const placeholders = {
        calculator: "Math expression (e.g., 25 * 18 + 7)",
        web_search: "Search query",
        python_exec: "Python code",
        word_count: "Text to analyze",
        data_sort: "Comma-separated values",
        text_stats: "Text to analyze",
        summarize: "Text to summarize",
        date_info: "(no input needed)",
        file_read: "File path",
        db_query: "SQL query",
        github_api: "operation|repo",
        api_call: "URL"
    };
    input.placeholder = placeholders[tool] || "Input";
}

async function executeTool() {
    const tool = document.getElementById("tool-select").value;
    const input = document.getElementById("tool-input").value;
    if (!tool) return;

    const result = document.getElementById("tool-result");
    result.textContent = "Executing...";

    try {
        const res = await fetch(`${API}/tools/execute`, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({tool: tool, input: {input: input}})
        }).then(r => r.json());
        result.textContent = JSON.stringify(res.result, null, 2);
    } catch (e) {
        result.textContent = "Error: " + e.message;
    }
}

// --- Memory ---
async function loadMemory() {
    const stats = await fetch(`${API}/memory/stats`).then(r => r.json());
    document.getElementById("memory-stats").innerHTML = `
        <div class="stat-mini"><div class="stat-label">Semantic Entries</div><div class="stat-value">${stats.semantic_count}</div></div>
        <div class="stat-mini"><div class="stat-label">Episodic Entries</div><div class="stat-value">${stats.episodic_count}</div></div>
        <div class="stat-mini"><div class="stat-label">Embedding Dim</div><div class="stat-value">${stats.embedding_dimensions}</div></div>
    `;
    searchMemory();
}

async function storeMemory() {
    const content = document.getElementById("memory-input").value.trim();
    if (!content) return;
    await fetch(`${API}/memory/store`, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({content: content, user_id: "default"})
    });
    document.getElementById("memory-input").value = "";
    loadMemory();
}

async function searchMemory() {
    const query = document.getElementById("memory-search").value.trim();
    if (!query) return;
    const results = await fetch(`${API}/memory/search`, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({query: query, user_id: "default"})
    }).then(r => r.json());

    const container = document.getElementById("memory-results");
    if (results.results.length === 0) {
        container.innerHTML = '<div class="memory-result">No results found.</div>';
        return;
    }
    container.innerHTML = results.results.map(r => `
        <div class="memory-result">
            <div class="memory-result-score">Score: ${r.score}</div>
            <div>${escapeHtml(r.content)}</div>
        </div>
    `).join("");
}

// --- Tasks ---
async function loadTasks() {
    const tasks = await fetch(`${API}/agent/tasks`).then(r => r.json());
    const container = document.getElementById("tasks-list");
    if (tasks.tasks.length === 0) {
        container.innerHTML = '<div class="task-item">No tasks executed yet. Use the chat to run tasks.</div>';
        return;
    }
    container.innerHTML = tasks.tasks.map(t => `
        <div class="task-item">
            <div class="task-header">
                <span class="task-agent">${t.agent_name}</span>
                <span class="task-status status-${t.status}">${t.status}</span>
            </div>
            <div class="task-goal">${escapeHtml(t.goal)}</div>
            <div class="task-response">${t.created_at}</div>
        </div>
    `).join("");
}

// --- Init ---
async function init() {
    const status = await fetch(`${API}/status`).then(r => r.json());
    document.getElementById("chat-stats").textContent =
        `${status.agents_registered} agents · ${status.tools_registered} tools · 3 modes`;
    loadAgents();
}

init();
document.getElementById("message-input").focus();
