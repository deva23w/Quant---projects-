# AI Resume Screening Platform

A production-grade **full-stack web application** for managing job candidates and scoring resume-to-job matches with an AI-powered keyword weighting engine.

## What It Does

HR teams and recruiters can:
- Add candidates with resume text — skills are **auto-detected** from the text
- Post job openings with required skills and descriptions
- Run **AI matching** to score and rank all candidates against any job
- View color-coded match scores (green/yellow/red) with skill breakdown
- Track recommendations: **Strong Match / Good Match / Consider / Not Recommended**

## Architecture

```
ai-resume-screening/
├── backend/
│   ├── app.py              # Flask application factory + blueprints
│   ├── routes/
│   │   ├── candidates.py   # Candidate CRUD + resume upload
│   │   ├── jobs.py         # Job posting CRUD
│   │   └── matches.py      # AI scoring + candidate ranking
│   ├── services/
│   │   └── scoring.py      # Weighted keyword matching engine (25+ skills)
│   ├── models/
│   │   └── database.py     # SQLite schema (candidates, jobs, matches)
│   └── requirements.txt
├── frontend/
│   ├── index.html          # Dashboard with stats, recent matches
│   ├── templates/
│   │   ├── add.html        # Add candidate form
│   │   └── stats.html      # Application statistics page
│   ├── styles/main.css     # Production CSS (sidebar nav, cards, tables)
│   └── scripts/app.js      # Full SPA-style frontend logic
├── tests/
└── README.md
```

## Tech Stack
- **Backend:** Python 3.10+, Flask, SQLite (WAL mode), Flask-CORS
- **Frontend:** HTML5, CSS3, vanilla JavaScript (no framework)
- **Scoring:** Weighted keyword matching with 25+ skill categories

## Quick Start

```bash
cd ai-resume-screening/backend
pip install flask flask-cors
python app.py
```

Open http://localhost:5000

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/candidates` | List all candidates |
| POST | `/api/candidates` | Add candidate (auto-detects skills) |
| GET | `/api/candidates/<id>` | Get candidate detail |
| DELETE | `/api/candidates/<id>` | Delete candidate |
| GET | `/api/jobs` | List all jobs |
| POST | `/api/jobs` | Create job posting |
| DELETE | `/api/jobs/<id>` | Delete job |
| POST | `/api/matches/score` | Score one resume against a job |
| POST | `/api/matches/job/<id>/rank` | Rank all candidates against a job |
| POST | `/api/matches/job/<id>/save` | Save match results |
| GET | `/api/matches/job/<id>` | Get saved matches |

## Scoring Engine

The scoring engine (`backend/services/scoring.py`) implements:
- **25+ weighted skills** across programming languages, frameworks, AI/ML, data, and infrastructure
- **Weighted matching** — critical skills (Python, REST API, LLM) carry more weight than secondary skills
- **Skill extraction** — regex word-boundary matching to avoid false positives
- **Recommendation logic** — maps scores to actionable recommendations

## Dashboard Views

1. **Dashboard** — Total candidates, open jobs, matches run, average score, recent matches table
2. **Candidates** — Full candidate list with detected skills, add/delete
3. **Jobs** — Job postings with salary ranges and status
4. **AI Matching** — Select a job, click rank, see all candidates scored with matched/missing skills
