"""Blend deterministic + judge dimensions into overall (plan §3).

Normalize within each engine by its per-dimension weights, then blend by engine_split.
When the judge is unavailable, fall back to the deterministic score alone.
"""
from __future__ import annotations

from ...models.schemas import DimensionScore, Engine, ScoreBreakdown


def _weighted(dims: list[DimensionScore], weights: dict[str, dict]) -> float:
    """Weighted mean of dim scores using rubric weights (dim -> {weight, ...})."""
    scored = [(d.score, weights[d.dimension]["weight"]) for d in dims if d.dimension in weights]
    total_w = sum(w for _, w in scored)
    if total_w == 0:
        return 0.0
    return sum(score * w for score, w in scored) / total_w


def aggregate(
    det_dims: list[DimensionScore],
    judge_dims: list[DimensionScore],
    rubric: dict,
) -> ScoreBreakdown:
    det_score = _weighted(det_dims, rubric["deterministic"])
    dims = list(det_dims)

    if judge_dims:
        judge_score = _weighted(judge_dims, rubric["judge"])
        split = rubric["engine_split"]
        overall = det_score * split["deterministic"] + judge_score * split["judge"]
        dims = list(det_dims) + list(judge_dims)
        judge_unavailable = False
    else:
        # Judge failed: deterministic-only score (plan §6).
        overall = det_score
        judge_unavailable = True

    return ScoreBreakdown(
        overall=round(overall, 1),
        dimensions=dims,
        judge_unavailable=judge_unavailable,
    )
