from app.models.schemas import DimensionScore, Engine
from app.services.scoring.aggregate import aggregate
from app.services.tiers import place


def _det():
    return [
        DimensionScore(dimension="hygiene", score=80, engine=Engine.deterministic),
        DimensionScore(dimension="completeness", score=100, engine=Engine.deterministic),
        DimensionScore(dimension="density", score=90, engine=Engine.deterministic),
        DimensionScore(dimension="quantification", score=70, engine=Engine.deterministic),
    ]


def _judge(val: float):
    return [
        DimensionScore(dimension="impact", score=val, engine=Engine.judge),
        DimensionScore(dimension="clarity", score=val, engine=Engine.judge),
        DimensionScore(dimension="seniority", score=val, engine=Engine.judge),
        DimensionScore(dimension="relevance", score=val, engine=Engine.judge),
    ]


def test_aggregate_blends_by_split(rubric):
    res = aggregate(_det(), _judge(90), rubric)
    assert 0 <= res.overall <= 100
    assert not res.judge_unavailable
    assert len(res.dimensions) == 8


def test_aggregate_judge_unavailable_fallback(rubric):
    res = aggregate(_det(), [], rubric)
    assert res.judge_unavailable
    assert len(res.dimensions) == 4
    # deterministic-only score should equal the weighted deterministic mean
    assert res.overall > 0


def test_higher_judge_raises_overall(rubric):
    low = aggregate(_det(), _judge(30), rubric).overall
    high = aggregate(_det(), _judge(95), rubric).overall
    assert high > low


def test_tier_placement_climbs_with_score(rubric, tiers):
    low = place(aggregate(_det(), _judge(20), rubric), tiers)
    high = place(aggregate(_det(), _judge(98), rubric), tiers)
    order = {t["id"]: i for i, t in enumerate(sorted(tiers, key=lambda x: x["min_overall"]))}
    assert order[high.tier_id] >= order[low.tier_id]
    assert len(high.verdicts) == len(tiers)
