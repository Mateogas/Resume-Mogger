from app.services.scoring.deterministic import (
    score_completeness,
    score_density,
    score_hygiene,
    score_quantification,
)


def test_completeness_full_vs_partial(strong_resume, weak_resume):
    assert score_completeness(strong_resume).score == 100.0
    weak = score_completeness(weak_resume)
    assert weak.score < 100.0
    assert "missing" in weak.detail


def test_quantification_rewards_numbers(strong_resume, weak_resume):
    strong = score_quantification(strong_resume)
    weak = score_quantification(weak_resume)
    assert strong.score > weak.score
    assert weak.score == 0.0  # no numbers in weak bullets


def test_hygiene_email_and_links(strong_resume, weak_resume):
    assert score_hygiene(strong_resume, "").score > score_hygiene(weak_resume, "").score


def test_density_penalizes_many_pages(strong_resume):
    one_page = score_density(strong_resume, page_count=1).score
    four_page = score_density(strong_resume, page_count=4).score
    assert one_page > four_page


def test_scores_bounded(strong_resume):
    for fn in (score_completeness, score_quantification):
        s = fn(strong_resume).score
        assert 0 <= s <= 100
