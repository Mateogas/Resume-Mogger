"""Deterministic, LLM-independent scoring (objective/mechanical dims, plan §3).

Pure functions over ParsedResume (+ raw text / page count). Fully unit-testable, stable.
Each returns a 0-100 score; the API wraps them as DimensionScore(engine=deterministic).
"""
from __future__ import annotations

import re

from ...models.schemas import DimensionScore, Engine, ParsedResume

_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_NUM_RE = re.compile(r"\d|%|\$")
_YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")


def all_bullets(resume: ParsedResume) -> list[str]:
    bullets: list[str] = []
    for exp in resume.experience:
        bullets.extend(exp.bullets)
    for proj in resume.projects:
        bullets.extend(proj.bullets)
    return bullets


def score_completeness(resume: ParsedResume) -> DimensionScore:
    """Core sections present: contact, experience, education, skills."""
    checks = {
        "contact": bool(resume.contact.email or resume.contact.links),
        "experience": bool(resume.experience),
        "education": bool(resume.education),
        "skills": bool(resume.skills),
    }
    have = [k for k, v in checks.items() if v]
    score = 100.0 * len(have) / len(checks)
    missing = [k for k, v in checks.items() if not v]
    detail = "all core sections present" if not missing else f"missing: {', '.join(missing)}"
    return DimensionScore(dimension="completeness", score=score, engine=Engine.deterministic, detail=detail)


def score_hygiene(resume: ParsedResume, raw_text: str) -> DimensionScore:
    """Contact info, valid email, links, dates present on experience."""
    has_email = bool(resume.contact.email and _EMAIL_RE.fullmatch(resume.contact.email.strip()))
    has_links = bool(resume.contact.links)
    dated = [e for e in resume.experience if e.start or e.end]
    date_ratio = (len(dated) / len(resume.experience)) if resume.experience else 0.0

    score = 0.0
    score += 35 if has_email else 0
    score += 25 if has_links else 0
    score += 40 * date_ratio
    detail = f"email={has_email}, links={has_links}, dated_roles={date_ratio:.0%}"
    return DimensionScore(dimension="hygiene", score=score, engine=Engine.deterministic, detail=detail)


def score_density(resume: ParsedResume, page_count: int) -> DimensionScore:
    """Length & bullet density. Penalize 3+ pages and walls of text / too-sparse roles."""
    bullets = all_bullets(resume)
    words = sum(len(b.split()) for b in bullets)

    # Page penalty: 1-2 pages ideal; 3+ pages drops fast.
    if page_count <= 2:
        page_score = 100.0
    elif page_count == 3:
        page_score = 60.0
    else:
        page_score = 30.0

    # Bullets-per-role: ~3-6 healthy.
    roles = max(len(resume.experience), 1)
    bpr = len(bullets) / roles
    if 3 <= bpr <= 6:
        bullet_score = 100.0
    elif bpr < 3:
        bullet_score = 60.0
    else:
        bullet_score = 70.0

    # Wall-of-text penalty: very long average bullet.
    avg_words = (words / len(bullets)) if bullets else 0
    wall_score = 100.0 if avg_words <= 30 else 60.0

    score = round(0.4 * page_score + 0.4 * bullet_score + 0.2 * wall_score, 1)
    detail = f"pages={page_count}, bullets/role={bpr:.1f}, avg_words/bullet={avg_words:.0f}"
    return DimensionScore(dimension="density", score=score, engine=Engine.deterministic, detail=detail)


def score_quantification(resume: ParsedResume) -> DimensionScore:
    """Share of bullets containing concrete numbers / % / $ (presence only)."""
    bullets = all_bullets(resume)
    if not bullets:
        return DimensionScore(
            dimension="quantification", score=0.0, engine=Engine.deterministic, detail="no bullets"
        )
    quantified = sum(1 for b in bullets if _NUM_RE.search(b))
    ratio = quantified / len(bullets)
    # Map ratio to score; ~50% quantified bullets is already strong.
    score = min(100.0, ratio * 200.0)
    detail = f"{quantified}/{len(bullets)} bullets quantified ({ratio:.0%})"
    return DimensionScore(dimension="quantification", score=round(score, 1), engine=Engine.deterministic, detail=detail)


def score_deterministic(resume: ParsedResume, raw_text: str, page_count: int) -> list[DimensionScore]:
    return [
        score_completeness(resume),
        score_hygiene(resume, raw_text),
        score_density(resume, page_count),
        score_quantification(resume),
    ]
