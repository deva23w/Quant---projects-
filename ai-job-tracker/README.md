# AI Job Tracker

A full-stack job application management system with AI-powered resume-to-job matching.

## Features
- **AI Match Scoring** — Automatically scores your resume against each job description using weighted keyword matching
- **Application Tracking** — Track company, role, URL, status, notes, and match score
- **Dashboard** — Clean UI with color-coded match scores (green/yellow/red)
- **Statistics** — Average match score, breakdown by status, total applications
- **REST API** — Full JSON API for programmatic access
- **Zero External Dependencies** — Flask is the only requirement

## Stack
Python · Flask · SQLite · Jinja2 · JavaScript (vanilla) · HTML5/CSS3

## Quick Start
```bash
pip install flask
python app.py
# Open http://localhost:5000
```

## API Endpoints
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/jobs` | List all jobs |
| POST | `/api/jobs` | Add a job (with resume for AI matching) |
| PUT | `/api/jobs/{id}` | Update job status/notes |
| DELETE | `/api/jobs/{id}` | Delete a job |

## Screenshots
Dashboard shows job cards with match scores, status pills, and links to listings.
Stats page provides summary metrics and status breakdown.
