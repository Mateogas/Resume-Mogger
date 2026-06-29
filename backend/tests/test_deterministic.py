from app.models.schemas import Education
from app.services.scoring.deterministic import (
    score_completeness,
    score_density,
    score_hygiene,
    score_quantification,
)


def test_completeness_full_vs_partial(strong_resume, weak_resume):
    # Job cohort: all four core sections present -> full marks.
    assert score_completeness(strong_resume, cohort="job").score == 100.0
    weak = score_completeness(weak_resume, cohort="job")
    assert weak.score < 100.0
    assert "missing" in weak.detail


def test_intern_completeness_does_not_penalize_missing_experience():
    """An intern with projects but no full-time job must not be penalized for it."""
    from app.models.schemas import Contact, ParsedResume, Project

    intern = ParsedResume(
        contact=Contact(email="s@u.edu", links=["github.com/s"]),
        education=[Education(degree="BS CS", school="State U")],
        skills=["Python", "React"],
        projects=[Project(name="App", bullets=["Built a thing used by 200 students."])],
        experience=[],  # no full-time experience
    )
    # Intern cohort: experience is NOT a required section; coverage stays full.
    intern_score = score_completeness(intern, cohort="intern").score
    # Job cohort would dock the missing experience section.
    job_score = score_completeness(intern, cohort="job").score
    assert intern_score > job_score


def test_intern_gpa_bands_and_missing_neutral():
    from app.models.schemas import Contact, ParsedResume, Project

    def resume(gpa):
        return ParsedResume(
            contact=Contact(email="s@u.edu", links=["github.com/s"]),
            education=[Education(degree="BS CS", school="State U", gpa=gpa)],
            skills=["Python"],
            projects=[Project(name="P", bullets=["x"])],
        )

    high = score_completeness(resume("3.9/4.0"), cohort="intern").score
    low = score_completeness(resume("2.5/4.0"), cohort="intern").score
    missing = score_completeness(resume(None), cohort="intern").score
    assert high > missing > low  # strong GPA helps; absence is neutral, not a penalty; sub-3.0 hurts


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
