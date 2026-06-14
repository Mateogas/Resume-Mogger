"""Tier placement + mogging verdicts (plan §4).

Place a resume in the highest tier whose `min_overall` it meets. Then produce a
head-to-head verdict vs every tier by comparing the judge dimension profile.
"""
from __future__ import annotations

from ..models.schemas import ScoreBreakdown, TierPlacement, TierVerdict

# How much the user's avg profile must beat/trail a tier's to count as mog/lose.
_MATCH_MARGIN = 5.0


def _placed_tier(overall: float, tiers: list[dict]) -> dict:
    ordered = sorted(tiers, key=lambda t: t["min_overall"])
    chosen = ordered[0]
    for t in ordered:
        if overall >= t["min_overall"]:
            chosen = t
    return chosen


def _profile_avg(scores: ScoreBreakdown, keys: list[str]) -> float:
    by_dim = {d.dimension: d.score for d in scores.dimensions}
    vals = [by_dim[k] for k in keys if k in by_dim]
    return sum(vals) / len(vals) if vals else scores.overall


def place(scores: ScoreBreakdown, tiers: list[dict]) -> TierPlacement:
    placed = _placed_tier(scores.overall, tiers)

    verdicts: list[TierVerdict] = []
    for t in sorted(tiers, key=lambda x: x["min_overall"]):
        profile_keys = list(t.get("profile", {}).keys())
        user_avg = _profile_avg(scores, profile_keys)
        tier_avg = sum(t["profile"].values()) / len(t["profile"]) if t.get("profile") else t["min_overall"]
        diff = user_avg - tier_avg
        if diff > _MATCH_MARGIN:
            result = "mogs"
        elif diff < -_MATCH_MARGIN:
            result = "loses"
        else:
            result = "matches"
        verdicts.append(TierVerdict(tier_id=t["id"], tier_name=t["name"], result=result))

    return TierPlacement(
        tier_id=placed["id"],
        tier_name=placed["name"],
        blurb=placed["blurb"],
        verdicts=verdicts,
    )
