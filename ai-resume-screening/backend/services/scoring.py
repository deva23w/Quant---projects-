"""AI Resume Scoring Engine — keyword + skill weighted matching with NLP-style scoring."""

import re
from collections import Counter

# Skill weights — higher = more critical to the role
SKILL_WEIGHTS = {
    # Programming languages
    "python": 3, "javascript": 3, "typescript": 3, "java": 2, "go": 2,
    "c++": 2, "c#": 2, "rust": 2, "ruby": 1, "php": 1, "swift": 2, "kotlin": 2,
    # Frameworks & libraries
    "react": 2, "vue": 2, "angular": 2, "next.js": 3, "node.js": 2, "express": 2,
    "flask": 2, "django": 2, "fastapi": 3, "spring": 2, "laravel": 1,
    # AI/ML
    "machine learning": 3, "deep learning": 3, "nlp": 3, "computer vision": 3,
    "llm": 3, "openai": 3, "langchain": 3, "pytorch": 3, "tensorflow": 3,
    "rag": 3, "vector database": 2, "pine script": 2, "mql5": 2,
    # Data & infrastructure
    "sql": 2, "postgresql": 2, "mysql": 1, "mongodb": 2, "redis": 2,
    "docker": 2, "kubernetes": 3, "aws": 2, "gcp": 2, "azure": 2,
    "linux": 2, "git": 1, "rest api": 3, "graphql": 2, "websocket": 2,
    # Soft / methodology
    "automation": 2, "devops": 2, "ci/cd": 2, "microservices": 2,
    "agile": 1, "scrum": 1, "testing": 1, "deployment": 1,
}

# Extract skill keywords from raw text
def extract_skills(text):
    """Extract recognized skills from raw text using word-boundary matching."""
    text_lower = text.lower()
    found = set()
    for skill in SKILL_WEIGHTS:
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text_lower):
            found.add(skill)
    return found

def score_match(resume_text, job_description, required_skills=None):
    """
    Score a resume against a job description.

    Returns a detailed scoring breakdown:
    - score: 0-100 overall match
    - skills_matched: skills found in both resume and job
    - skills_missing: skills in job but not in resume
    - strengths: high-weight skills matched
    - weaknesses: high-weight skills missing
    - recommendation: Strong Match / Good Match / Consider / Not Recommended
    """
    resume_skills = extract_skills(resume_text)

    # Combine job description + explicitly required skills
    job_text = job_description
    if required_skills:
        job_text += " " + " ".join(required_skills)
    job_skills = extract_skills(job_text)

    # Weighted scoring
    total_weight = 0
    matched_weight = 0

    skills_matched = []
    skills_missing = []
    strengths = []
    weaknesses = []

    for skill in job_skills:
        weight = SKILL_WEIGHTS.get(skill, 1)
        total_weight += weight
        if skill in resume_skills:
            matched_weight += weight
            skills_matched.append(skill)
            if weight >= 3:
                strengths.append(skill)
        else:
            skills_missing.append(skill)
            if weight >= 3:
                weaknesses.append(skill)

    score = round((matched_weight / total_weight) * 100) if total_weight > 0 else 0

    # Recommendation based on score
    if score >= 80:
        recommendation = "Strong Match"
    elif score >= 65:
        recommendation = "Good Match"
    elif score >= 45:
        recommendation = "Consider"
    else:
        recommendation = "Not Recommended"

    return {
        "score": score,
        "skills_matched": sorted(skills_matched),
        "skills_missing": sorted(skills_missing),
        "strengths": sorted(strengths),
        "weaknesses": sorted(weaknesses),
        "recommendation": recommendation,
    }

def rank_candidates(candidates, job_description, required_skills=None):
    """Rank multiple candidates against a job, sorted by score descending."""
    ranked = []
    for c in candidates:
        result = score_match(c["resume_text"], job_description, required_skills)
        ranked.append({
            "candidate_id": c["id"],
            "name": c["name"],
            **result
        })
    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked
