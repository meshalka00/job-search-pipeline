"""
Filter scraped jobs against Ivan's criteria.
Returns (matched, score) per job.
"""

import re

# ── Keywords ──────────────────────────────────────────────────────────────────

ROLE_KEYWORDS = [
    "werkstudent", "studentische hilfskraft", "hiwi", "student assistant",
    "research assistant", "wissenschaftliche hilfskraft", "studentenjob",
    "praktikum",  # lower priority but included
]

DATA_KEYWORDS = [
    "data", "analytics", "analyst", "statistik", "statistics",
    "research", "forschung", "quantitative", "sql", "python",
    "machine learning", "bi ", "business intelligence", "dashboard",
    "crm", "marketing analytics", "hr analytics", "social science",
    "computational", "survey", "umfrage",
    "data science", "nlp", "visualization", "visualisierung",
    "sozialforschung", "sozialwissenschaft", "empirisch",
    "auswertung", "datenanalyse",
]

LOCATION_KEYWORDS = [
    "karlsruhe", "mannheim", "heidelberg", "remote", "homeoffice",
    "home office", "hybrid", "germany", "deutschland", "bundesweit",
]

NEGATIVE_KEYWORDS = [
    "vollzeit", "full-time", "festanstellung", "senior", "lead",
    "director", "manager", "geschäftsführer", "vorstand",
    "ausbildung",  # apprenticeship ≠ Werkstudent
    "sales representative", "fahrradkurier", "lieferbote",
    "freelance", "freiberuflich", "physicist", "physiker",
    "fahrer", "kassierer", "lagerarbeiter",
    # Academic positions not suitable for Ivan (too senior)
    "professur", "professor", "postdoc", "postdoktor",
    "doktorand", "phd position", "ph.d.", "tenure-track",
    "juniorprofessur", "w1", "w2", "w3",
]

ENGLISH_SIGNALS = [
    "english", "englisch", "working language english",
    "international", "bilingual",
]

# Institutions we care about specifically
PRIORITY_COMPANIES = [
    "gesis", "siemens", "ionos", "sap", "harman",
    "flaschenpost", "trustyou", "heidelberg institute",
    "mannheim", "heidelberg university",
]


# ── Scorer ────────────────────────────────────────────────────────────────────

def _text(job: dict) -> str:
    return " ".join([
        job.get("title", ""),
        job.get("company", ""),
        job.get("location", ""),
        job.get("snippet", ""),
    ]).lower()


def score_job(job: dict) -> tuple[int, list[str]]:
    """
    Returns (score 0-100, list of matched reasons).
    """
    text = _text(job)
    score = 0
    reasons = []

    # Role type — mandatory bucket
    role_hit = False
    for kw in ROLE_KEYWORDS:
        if kw in text:
            score += 20
            reasons.append(f"role:{kw}")
            role_hit = True
            break

    if not role_hit:
        score -= 10  # Not obviously student-level

    # Data / research domain
    data_hits = [kw for kw in DATA_KEYWORDS if kw in text]
    if data_hits:
        score += min(len(data_hits) * 8, 32)
        reasons.append(f"domain:{','.join(data_hits[:3])}")

    # Location
    loc_hits = [kw for kw in LOCATION_KEYWORDS if kw in text]
    if loc_hits:
        score += 15
        reasons.append(f"location:{','.join(loc_hits[:2])}")
    else:
        score -= 15  # No location match is a red flag

    # English language signal
    if any(kw in text for kw in ENGLISH_SIGNALS):
        score += 10
        reasons.append("english_ok")

    # Priority company / institution
    company_lower = job.get("company", "").lower()
    for pc in PRIORITY_COMPANIES:
        if pc in company_lower or pc in text:
            score += 12
            reasons.append(f"priority_company:{pc}")
            break

    # Negative signals
    neg_hits = [kw for kw in NEGATIVE_KEYWORDS if kw in text]
    if neg_hits:
        score -= len(neg_hits) * 10
        reasons.append(f"negative:{','.join(neg_hits)}")

    # Clamp to 0-100
    score = max(0, min(100, score))
    return score, reasons


def label(score: int) -> str:
    if score >= 65:
        return "Отлично"
    if score >= 40:
        return "Возможно"
    return "Слабо"


def filter_jobs(jobs: list[dict], min_score: int = 30) -> list[dict]:
    """
    Adds score/label/reasons to each job, returns those above min_score,
    sorted by score descending.
    """
    scored = []
    for job in jobs:
        s, reasons = score_job(job)
        job["score"]   = s
        job["label"]   = label(s)
        job["reasons"] = "; ".join(reasons)
        if s >= min_score:
            scored.append(job)

    scored.sort(key=lambda j: j["score"], reverse=True)
    print(f"Filtered: {len(scored)} / {len(jobs)} jobs passed (min_score={min_score})")
    return scored
