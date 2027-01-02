/* Autonomous AI Agent — Control Panel JS */
const API = "/api";

// Load agent status and tools on page load
async function loadStatus() {
    const status = await fetch(`${API}/agent/status`).then(r => r.json());
    document.getElementById("status-text").textContent = status.status;
    document.getElementById("tool-count").textContent = status.tools_available.length;
    document.getElementById("stat-total").textContent = status.total_tasks;
    document.getElementById("stat-completed").textContent = status.completed_tasks;
    document.getElementById("stat-tools").textContent = status.tools_available.length;
    renderTools(status.tools_available);
}

function renderTools(tools) {
    const container = document.getElementById("tools-list");
    container.innerHTML = tools.map(t => `
        <div class="tool-item">
            <strong>${t.name}</strong>
            <span>${t.description}</span>
        </div>
    `).join("");
}

async function loadTasks() {
    const tasks = await fetch(`${API}/agent/tasks`).then(r => r.json());
    const container = document.getElementById("task-history");
    if (tasks.length === 0) {
        container.innerHTML = `<p class="empty">No tasks executed yet. Run a task above.</p>`;
        return;
    }
    container.innerHTML = tasks.map(t => `
        <div class="task-item" onclick="viewTask('${t.id}')">
            <div class="task-item-header">
                <span class="task-item-id">${t.id}</span>
                <span class="task-item-status status-${t.status}">${t.status}</span>
            </div>
            <div class="task-item-goal">${t.goal}</div>
        </div>
    `).join("");
}

async function executeTask() {
    const goal = document.getElementById("task-goal").value.trim();
    if (!goal) return;

    const btn = document.getElementById("execute-btn");
    btn.disabled = true;
    btn.textContent = "Agent Running...";

    // Show loading in output
    const output = document.getElementById("execution-output");
    output.innerHTML = `<div class="exec-step step-plan">
        <div class="exec-step-header">🔄 Agent is planning and executing...</div>
        <div class="exec-step-content">Processing goal: "${goal}"</div>
    </div>`;

    try {
        const res = await fetch(`${API}/agent/task`, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({goal})
        }).then(r => r.json());

        renderExecution(res);
        loadStatus();
        loadTasks();
    } catch (e) {
        output.innerHTML = `<div class="exec-step step-result" style="border-color:#e5484d;background:#ffebee">
            <div class="exec-step-header">❌ Error</div>
            <div class="exec-step-content">${e.message}</div>
        </div>`;
    }

    btn.disabled = false;
    btn.textContent = "Run Agent";
}

function renderExecution(task) {
    const output = document.getElementById("execution-output");

    let html = `
        <div class="exec-step step-plan">
            <div class="exec-step-header">📋 Task: ${task.task_id}</div>
            <div class="exec-step-content">Goal: ${task.goal}<br>Status: ${task.status}</div>
        </div>
    `;

    // Plan
    html += `<div class="exec-step step-plan">
        <div class="exec-step-header">📐 Execution Plan (${task.plan.length} steps)</div>
        <div class="exec-step-content">${task.plan.map((s, i) => `Step ${i+1}: ${s.action} — ${s.description}`).join("\n")}</div>
    </div>`;

    // Steps
    task.steps.forEach((step, i) => {
        html += `<div class="exec-step step-result">
            <div class="exec-step-header">✅ Step ${step.step}: ${step.action}</div>
            <div class="exec-step-content">${step.description}<br><br>Result: ${formatResult(step.result)}</div>
        </div>`;
    });

    output.innerHTML = html;
}

function formatResult(result) {
    if (typeof result === 'string') return result;
    if (result && typeof result === 'object') {
        return JSON.stringify(result, null, 2);
    }
    return String(result);
}

async function viewTask(taskId) {
    const task = await fetch(`${API}/agent/task/${taskId}`).then(r => r.json());
    renderExecution(task);
    // Scroll to output
    document.getElementById("execution-output").scrollIntoView({behavior: "smooth"});
}

// Load on page load
loadStatus();
loadTasks();
