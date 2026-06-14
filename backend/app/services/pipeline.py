"""End-to-end orchestration: PDF bytes -> ScoreResult (plan pipeline)."""
from __future__ import annotations

import logging

from ..models.schemas import ParsedResume, ScoreResult
from .llm_client import LLMClient
from .parser import parse_resume
from .pdf_extract import assert_looks_like_resume, extract_text
from .scoring.aggregate import aggregate
from .scoring.deterministic import score_deterministic
from .scoring.llm_judge import judge_resume
from .tiers import place

log = logging.getLogger(__name__)


def parse_pdf(data: bytes, llm: LLMClient) -> tuple[ParsedResume, str, int]:
    """Extract + sanity-gate + structured parse. Raises PipelineError on bad input."""
    extracted = extract_text(data)              # may raise NoTextExtracted
    assert_looks_like_resume(extracted.text)    # may raise NotAResume
    parsed = parse_resume(extracted.text, llm)
    return parsed, extracted.text, extracted.page_count


def score_pdf(data: bytes, llm: LLMClient, rubric: dict, tiers: list[dict]) -> ScoreResult:
    parsed, raw_text, page_count = parse_pdf(data, llm)

    det_dims = score_deterministic(parsed, raw_text, page_count)

    judge_dims = []
    feedback: list[str] = []
    flags: list[str] = []
    try:
        judge_dims, feedback = judge_resume(parsed, raw_text, rubric, llm)
    except Exception as err:  # judge failure -> deterministic-only fallback (plan §6)
        log.warning("judge failed, falling back to deterministic-only: %s", err)
        flags.append("judge_unavailable")

    scores = aggregate(det_dims, judge_dims, rubric)
    placement = place(scores, tiers)

    if not feedback:
        feedback = _fallback_feedback(det_dims)

    return ScoreResult(
        parsed=parsed,
        scores=scores,
        placement=placement,
        feedback=feedback,
        flags=flags,
    )


def _fallback_feedback(det_dims) -> list[str]:
    """Deterministic feedback when the LLM judge is unavailable."""
    tips = []
    for d in sorted(det_dims, key=lambda x: x.score)[:3]:
        tips.append(f"Improve {d.dimension} (score {d.score:.0f}): {d.detail}.")
    return tips
