"""LLM judge: subjective dims scored against band-anchored rubric (plan §3, §5).

Input = parsed JSON (primary) + raw text (fallback context). Output forced to
{dim: {score, band, evidence_quote}}. Returns DimensionScore list + feedback lines.
Raises on transport/JSON failure so the caller can fall back to deterministic-only.
"""
from __future__ import annotations

from ...models.schemas import DimensionScore, Engine, ParsedResume
from ..llm_client import LLMClient

_SYSTEM = (
    "You are a strict but fair senior tech recruiter scoring a software resume. "
    "Score each dimension 0-100 by matching the resume to the closest band descriptor. "
    "Cite a real line from the resume as evidence. Return ONLY JSON."
)


def _render_bands(rubric: dict) -> str:
    lines = []
    for dim, cfg in rubric["judge"].items():
        lines.append(f"\n{dim}:")
        for b in cfg["bands"]:
            lines.append(f"  {b['min']}-{b['max']} ({b['label']}): {b['desc']}")
    return "\n".join(lines)


def _build_prompt(resume: ParsedResume, raw_text: str, rubric: dict) -> str:
    dims = list(rubric["judge"].keys())
    shape = ", ".join(f'"{d}": {{"score": int, "band": str, "evidence_quote": str}}' for d in dims)
    return (
        "Score these dimensions using the band descriptors below.\n"
        f"Bands:{_render_bands(rubric)}\n\n"
        f"Return JSON: {{ {shape}, \"feedback\": [str, str, str] }}\n"
        "feedback = 3-5 concrete, line-citing improvements for the weakest dimensions.\n\n"
        f"Structured resume:\n{resume.model_dump_json(indent=2)}\n\n"
        f"Raw resume text (fallback, may contain detail the structured form missed):\n"
        f"'''\n{raw_text}\n'''"
    )


def judge_resume(
    resume: ParsedResume, raw_text: str, rubric: dict, llm: LLMClient
) -> tuple[list[DimensionScore], list[str]]:
    raw = llm.complete_json(_SYSTEM, _build_prompt(resume, raw_text, rubric))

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
