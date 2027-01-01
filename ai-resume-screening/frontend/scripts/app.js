/* AI Resume Screening Platform — Frontend JavaScript */

const API = "http://localhost:5000/api";

// --- View Navigation ---
function showView(name) {
    document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
    document.querySelectorAll(".nav-item").forEach(n => n.classList.remove("active"));
    document.getElementById("view-" + name).classList.add("active");
    event.currentTarget.classList.add("active");

    if (name === "dashboard") loadDashboard();
    if (name === "candidates") loadCandidates();
    if (name === "jobs") loadJobs();
    if (name === "match") loadMatchJobs();
}

// --- Dashboard ---
async function loadDashboard() {
    try {
        const [cRes, jRes, mRes] = await Promise.all([
            fetch(`${API}/candidates`).then(r => r.json()),
            fetch(`${API}/jobs`).then(r => r.json()),
            fetch(`${API}/matches`).then(r => r.json())
        ]);

        document.getElementById("stat-candidates").textContent = cRes.length;
        document.getElementById("stat-jobs").textContent = jRes.filter(j => j.status === "Active").length;
        document.getElementById("stat-matches").textContent = mRes.length;

        const avg = mRes.length > 0
            ? Math.round(mRes.reduce((s, m) => s + m.score, 0) / mRes.length)
            : 0;
        document.getElementById("stat-avg").textContent = avg + "%";

        const tbody = document.getElementById("recent-matches");
        tbody.innerHTML = mRes.slice(0, 10).map(m => `
            <tr>
                <td>${m.candidate_name || 'N/A'}</td>
                <td>Job #${m.job_id}</td>
                <td><strong>${m.score}%</strong></td>
                <td><span class="badge ${m.score >= 80 ? 'badge-live' : 'badge-warn'}">${m.recommendation}</span></td>
            </tr>
        `).join("") || `<tr><td colspan="4" class="empty">No matches yet.</td></tr>`;
    } catch (e) {
        console.error("Dashboard load error:", e);
    }
}

// --- Candidates ---
async function loadCandidates() {
    const data = await fetch(`${API}/candidates`).then(r => r.json());
    const tbody = document.getElementById("candidates-list");
    tbody.innerHTML = data.map(c => `
        <tr>
            <td>${c.name}</td>
            <td>${c.email || '-'}</td>
            <td>${(c.skills || '').split(',').filter(Boolean).join(', ') || '-'}</td>
            <td>${c.experience_years || 0} yrs</td>
            <td>${c.created_at}</td>
            <td><button class="btn btn-danger btn-sm" onclick="deleteCandidate(${c.id})">Delete</button></td>
        </tr>
    `).join("") || `<tr><td colspan="6" class="empty">No candidates. Add one to get started.</td></tr>`;
}

function showAddCandidate() {
    document.getElementById("modal-title").textContent = "Add Candidate";
    document.getElementById("modal-body").innerHTML = `
        <div class="form-group">
            <label>Full Name</label>
            <input type="text" id="c-name" placeholder="Jane Doe">
        </div>
        <div class="form-group">
            <label>Email</label>
            <input type="email" id="c-email" placeholder="jane@email.com">
        </div>
        <div class="form-group">
            <label>Phone</label>
            <input type="text" id="c-phone" placeholder="+91...">
        </div>
        <div class="form-group">
            <label>Resume Text (skills are auto-detected)</label>
            <textarea id="c-resume" placeholder="Paste resume text here. Skills like Python, JavaScript, React, etc. will be auto-extracted."></textarea>
        </div>
        <div class="form-group">
            <label>Experience (years)</label>
            <input type="number" id="c-exp" value="0" min="0" max="50">
        </div>
        <button class="btn btn-primary" onclick="saveCandidate()">Save Candidate</button>
    `;
    document.getElementById("modal").style.display = "flex";
}

async function saveCandidate() {
    const body = {
        name: document.getElementById("c-name").value,
        email: document.getElementById("c-email").value,
        phone: document.getElementById("c-phone").value,
        resume_text: document.getElementById("c-resume").value,
        experience_years: parseInt(document.getElementById("c-exp").value) || 0
    };
    const res = await fetch(`${API}/candidates`, {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify(body)
    }).then(r => r.json());
    closeModal();
    if (res.id) { alert("Candidate added! Skills detected: " + (res.skills_detected || []).join(", ")); loadCandidates(); }
}

async function deleteCandidate(id) {
    if (!confirm("Delete this candidate?")) return;
    await fetch(`${API}/candidates/${id}`, { method: "DELETE" });
    loadCandidates();
}

// --- Jobs ---
async function loadJobs() {
    const data = await fetch(`${API}/jobs`).then(r => r.json());
    const tbody = document.getElementById("jobs-list");
    tbody.innerHTML = data.map(j => `
        <tr>
            <td>${j.title}</td>
            <td>${j.company}</td>
            <td>${j.location || 'Remote'}</td>
            <td>${j.salary_min ? '₹' + j.salary_min : '-'} – ${j.salary_max ? '₹' + j.salary_max : '-'}</td>
            <td><span class="badge badge-live">${j.status}</span></td>
            <td><button class="btn btn-danger btn-sm" onclick="deleteJob(${j.id})">Delete</button></td>
        </tr>
    `).join("") || `<tr><td colspan="6" class="empty">No jobs. Add one to get started.</td></tr>`;
}

function showAddJob() {
    document.getElementById("modal-title").textContent = "Add Job Posting";
    document.getElementById("modal-body").innerHTML = `
        <div class="form-group">
            <label>Job Title</label>
            <input type="text" id="j-title" placeholder="Full Stack Developer">
        </div>
        <div class="form-group">
            <label>Company</label>
            <input type="text" id="j-company" placeholder="Acme Corp">
        </div>
        <div class="form-group">
            <label>Location</label>
            <input type="text" id="j-location" placeholder="Remote / Bangalore">
        </div>
        <div class="form-group">
            <label>Salary Min / Max (INR)</label>
            <div style="display:flex;gap:10px;">
                <input type="number" id="j-min" placeholder="75000">
                <input type="number" id="j-max" placeholder="100000">
            </div>
        </div>
        <div class="form-group">
            <label>Required Skills (comma-separated)</label>
            <input type="text" id="j-skills" placeholder="Python, REST API, React">
        </div>
        <div class="form-group">
            <label>Job Description</label>
            <textarea id="j-desc" placeholder="Full job description..."></textarea>
        </div>
        <button class="btn btn-primary" onclick="saveJob()">Save Job</button>
    `;
    document.getElementById("modal").style.display = "flex";
}

async function saveJob() {
    const body = {
        title: document.getElementById("j-title").value,
        company: document.getElementById("j-company").value,
        location: document.getElementById("j-location").value,
        salary_min: parseInt(document.getElementById("j-min").value) || null,
        salary_max: parseInt(document.getElementById("j-max").value) || null,
        required_skills: document.getElementById("j-skills").value,
        description: document.getElementById("j-desc").value
    };
    const res = await fetch(`${API}/jobs`, {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify(body)
    }).then(r => r.json());
    closeModal();
    if (res.id) { alert("Job added!"); loadJobs(); }
}

async function deleteJob(id) {
    if (!confirm("Delete this job?")) return;
    await fetch(`${API}/jobs/${id}`, { method: "DELETE" });
    loadJobs();
}

// --- AI Matching ---
async function loadMatchJobs() {
    const data = await fetch(`${API}/jobs`).then(r => r.json());
    const sel = document.getElementById("match-job-select");
    sel.innerHTML = `<option value="">— Choose a job —</option>` +
        data.map(j => `<option value="${j.id}">${j.title} — ${j.company}</option>`).join("");
}

async function runRanking() {
    const jobId = document.getElementById("match-job-select").value;
    if (!jobId) return;

    const results = await fetch(`${API}/matches/job/${jobId}/rank`, { method: "POST" })
        .then(r => r.json());

    const container = document.getElementById("ranking-results");
    if (!results.ranked_candidates || results.ranked_candidates.length === 0) {
        container.innerHTML = `<p class="empty">No candidates to rank. Add candidates first.</p>`;
        return;
    }

    container.innerHTML = results.ranked_candidates.map(c => `
        <div class="ranking-card score-${c.score >= 80 ? 'high' : c.score >= 65 ? 'mid' : 'low'}">
            <div class="ranking-header">
                <span class="ranking-name">${c.name}</span>
                <span class="ranking-score">${c.score}%</span>
            </div>
            <div class="ranking-skills">
                <strong>Matched:</strong> <span class="matched">${(c.skills_matched || []).join(", ") || "None"}</span><br>
                <strong>Missing:</strong> <span class="missing">${(c.skills_missing || []).join(", ") || "None"}</span>
            </div>
            <div style="margin-top:6px;">
                <span class="badge badge-live">${c.recommendation}</span>
            </div>
        </div>
    `).join("");

    // Save results
    await fetch(`${API}/matches/job/${jobId}/save`, {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({ candidates: results.ranked_candidates })
    });
}

function closeModal() {
    document.getElementById("modal").style.display = "none";
}

// Initial load
loadDashboard();
