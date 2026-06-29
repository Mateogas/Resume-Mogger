"""LLM judge: subjective dims scored against band-anchored rubric (plan §3, §5).

Input = parsed JSON (primary) + raw text (fallback context). Output forced to
{dim: {score, band, evidence_quote}}. Returns DimensionScore list + feedback lines.
Raises on transport/JSON failure so the caller can fall back to deterministic-only.
"""
from __future__ import annotations

from ...models.schemas import DimensionScore, Engine, ParsedResume
from ..llm_client import LLMClient

# Fallback persona when a cohort's rubric omits judge_guidance (legacy/job calibration).
_DEFAULT_SYSTEM = (
    "You are a demanding FAANG hiring-committee reviewer scoring a software resume. "
    "Grade STRICTLY and use the full 0-100 range. Calibration you MUST follow: a competent "
    "but ordinary resume lands 55-70 on most dimensions; 85+ is RARE and requires genuinely "
    "exceptional, quantified, high-scope evidence; 90+ is reserved for the top ~5% "
    "(staff/senior impact at real scale). Plain duty descriptions ('developed APIs', 'worked "
    "with the team') are average, not elite. When unsure, score LOWER. "
    "Match each dimension to the closest band descriptor and cite a real line as evidence. "
    "Return ONLY JSON."
)


def _render_bands(rubric: dict) -> str:
    """Render band descriptors, interleaving a concrete few-shot `example:` line where present."""
    lines = []
    for dim, cfg in rubric["judge"].items():
        lines.append(f"\n{dim}:")
        for b in cfg["bands"]:
            lines.append(f"  {b['min']}-{b['max']} ({b['label']}): {b['desc']}")
            if b.get("example"):
                lines.append(f"      example: {b['example']}")
    return "\n".join(lines)


def _captured_chars(resume: ParsedResume) -> int:
    """Rough count of resume text the parser actually captured (for thin-parse check)."""
    c = resume.contact
    parts = [resume.summary or "", c.name or "", c.email or "", *c.links, *resume.skills]
    for e in resume.experience:
        parts += [e.title or "", e.company or "", e.start or "", e.end or "", *e.bullets]
    for ed in resume.education:
        parts += [ed.degree or "", ed.school or "", ed.start or "", ed.end or ""]
    for p in resume.projects:
        parts += [p.name or "", *p.bullets]
    return sum(len(x) for x in parts)


def _parse_is_thin(resume: ParsedResume, raw_text: str) -> bool:
    """True when the parser likely dropped content → worth sending raw text as fallback."""
    bullets = sum(len(e.bullets) for e in resume.experience) + sum(
        len(p.bullets) for p in resume.projects
    )
    if bullets == 0:
        return True
    # Parser captured far less than the source → structure probably lost.
    return _captured_chars(resume) < 0.4 * len(raw_text)


def _build_prompt(resume: ParsedResume, raw_text: str, rubric: dict, include_raw: bool) -> str:
    dims = list(rubric["judge"].keys())
    shape = ", ".join(f'"{d}": {{"score": int, "band": str, "evidence_quote": str}}' for d in dims)
    prompt = (
        "Score these dimensions using the band descriptors below.\n"
        f"Bands:{_render_bands(rubric)}\n\n"
        f"Return JSON: {{ {shape}, \"feedback\": [str, str, str] }}\n"
        "feedback = 3-5 concrete, line-citing improvements for the weakest dimensions.\n\n"
        f"Resume:\n{resume.model_dump_json()}"
    )
    if include_raw:
        # Only when the structured parse looks incomplete — avoids sending content twice.
        prompt += f"\n\nRaw resume text (the structured form may have missed detail):\n'''\n{raw_text}\n'''"
    return prompt


def judge_resume(
    resume: ParsedResume, raw_text: str, rubric: dict, llm: LLMClient
) -> tuple[list[DimensionScore], list[str]]:
    include_raw = _parse_is_thin(resume, raw_text)
    system = rubric.get("judge_guidance", _DEFAULT_SYSTEM)
    raw = llm.complete_json(system, _build_prompt(resume, raw_text, rubric, include_raw))

    scores: list[DimensionScore] = []
    for dim in rubric["judge"]:
        d = raw.get(dim, {}) or {}
        score = float(d.get("score", 0))
        score = max(0.0, min(100.0, score))
        scores.append(
            DimensionScore(
                dimension=dim,
                score=score,
                engine=Engine.judge,
                band=d.get("band"),
                evidence=d.get("evidence_quote"),
            )
        )

    feedback = [str(x) for x in (raw.get("feedback") or [])][:5]
    return scores, feedback
