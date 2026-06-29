"""Deterministic, LLM-independent scoring (objective/mechanical dims, plan §3).

Pure functions over ParsedResume (+ raw text / page count). Fully unit-testable, stable.
Each returns a 0-100 score; the API wraps them as DimensionScore(engine=deterministic).
"""
from __future__ import annotations

import re

from ...models.schemas import DimensionScore, Engine, ParsedResume
from ...settings import DEFAULT_COHORT

_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_NUM_RE = re.compile(r"\d|%|\$")
_YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")
_GPA_RE = re.compile(r"(\d(?:\.\d+)?)")


def all_bullets(resume: ParsedResume) -> list[str]:
    bullets: list[str] = []
    for exp in resume.experience:
        bullets.extend(exp.bullets)
    for proj in resume.projects:
        bullets.extend(proj.bullets)
    return bullets


def _best_gpa(resume: ParsedResume) -> float | None:
    """Highest numeric GPA found across education entries, or None if absent/unparseable."""
    vals = []
    for ed in resume.education:
        if ed.gpa:
            m = _GPA_RE.search(ed.gpa)
            if m:
                vals.append(float(m.group(1)))
    return max(vals) if vals else None


def _academic_score(resume: ParsedResume) -> tuple[float, str]:
    """Intern-only academic strength from GPA + coursework. Missing GPA is NEUTRAL, not penalized."""
    gpa = _best_gpa(resume)
    if gpa is None:
        a = 65.0                 # omitted GPA — neutral; many strong applicants drop a weak GPA
    elif gpa >= 3.5:
        a = 100.0
    elif gpa >= 3.0:
        a = 75.0
    else:
        a = 55.0                 # sub-3.0 listed
    has_coursework = any(ed.coursework for ed in resume.education)
    if has_coursework:
        a = min(100.0, a + 10.0)
    return a, f"gpa={gpa if gpa is not None else 'n/a'}, coursework={has_coursework}"


def score_completeness(resume: ParsedResume, cohort: str = DEFAULT_COHORT) -> DimensionScore:
    """Core sections present for the cohort. Intern: projects substitute for experience + academics fold."""
    if cohort == "intern":
        # Experience optional for interns; projects + education(+academics) carry completeness.
        checks = {
            "contact": bool(resume.contact.email or resume.contact.links),
            "education": bool(resume.education),
            "projects": bool(resume.projects),
            "skills": bool(resume.skills),
        }
    else:
        checks = {
            "contact": bool(resume.contact.email or resume.contact.links),
            "experience": bool(resume.experience),
            "education": bool(resume.education),
            "skills": bool(resume.skills),
        }
    have = [k for k, v in checks.items() if v]
    coverage = 100.0 * len(have) / len(checks)
    missing = [k for k, v in checks.items() if not v]
    detail = "all core sections present" if not missing else f"missing: {', '.join(missing)}"

    score = coverage
    if cohort == "intern":
        # Fold academics in as 20% of completeness (GPA + coursework matter for interns).
        academic, acad_detail = _academic_score(resume)
        score = round(0.8 * coverage + 0.2 * academic, 1)
        detail = f"{detail}; {acad_detail}"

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


def score_deterministic(
    resume: ParsedResume, raw_text: str, page_count: int, cohort: str = DEFAULT_COHORT
) -> list[DimensionScore]:
    return [
        score_completeness(resume, cohort),
        score_hygiene(resume, raw_text),
        score_density(resume, page_count),
        score_quantification(resume),
    ]
