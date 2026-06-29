import fitz  # PyMuPDF — used to synthesize a test PDF
import pytest

from app.errors import NoTextExtracted, NotAResume
from app.services.parser import parse_resume
from app.services.pdf_extract import assert_looks_like_resume, extract_text
from app.services.pipeline import compare_pdfs, score_pdf
from tests.conftest import FakeLLM

PARSE_OBJ = {
    "contact": {"name": "Jane", "email": "jane@dev.io", "phone": None, "links": ["github.com/jane"]},
    "summary": "Engineer.",
    "experience": [
        {"title": "SWE", "company": "BigCo", "start": "2020", "end": "2024",
         "bullets": ["Cut latency 40% saving $1M.", "Led team of 5."]}
    ],
    "education": [{"degree": "BS CS", "school": "State U", "start": None, "end": "2018"}],
    "skills": ["Python", "Go"],
    "projects": [],
}

JUDGE_OBJ = {
    "impact": {"score": 88, "band": "strong", "evidence_quote": "Cut latency 40% saving $1M."},
    "clarity": {"score": 80, "band": "strong", "evidence_quote": "Led team of 5."},
    "seniority": {"score": 85, "band": "strong", "evidence_quote": "Led team of 5."},
    "relevance": {"score": 82, "band": "strong", "evidence_quote": "Python, Go"},
    "feedback": ["Quantify more bullets.", "Add scope to leadership claims."],
}


def _make_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    return doc.tobytes()


def test_parse_resume_with_fake_llm():
    llm = FakeLLM(parse_obj=PARSE_OBJ)
    parsed = parse_resume("some resume text", llm)
    assert parsed.contact.email == "jane@dev.io"
    assert parsed.experience[0].title == "SWE"


def test_parse_extracts_intern_fields():
    """GPA, coursework, and involvement must round-trip through the schema."""
    obj = {
        **PARSE_OBJ,
        "education": [{"degree": "BS CS", "school": "State U", "gpa": "3.9/4.0",
                       "coursework": ["Operating Systems", "Distributed Systems"]}],
        "involvement": [{"org": "ACM", "role": "President", "bullets": ["Ran a hackathon."]}],
    }
    parsed = parse_resume("text", FakeLLM(parse_obj=obj))
    assert parsed.education[0].gpa == "3.9/4.0"
    assert "Operating Systems" in parsed.education[0].coursework
    assert parsed.involvement[0].org == "ACM"


def test_extract_raises_on_empty_pdf():
    blank = _make_pdf("")  # no text
    with pytest.raises(NoTextExtracted):
        extract_text(blank)


def test_sanity_gate_rejects_non_resume():
    with pytest.raises(NotAResume):
        assert_looks_like_resume("this is just a random short note with nothing useful")


def test_pipeline_end_to_end(rubric, tiers):
    text = (
        "Jane Dev  jane@dev.io  github.com/jane\n"
        "EXPERIENCE\nSWE, BigCo 2020-2024\nCut latency 40% saving $1M\n"
        "EDUCATION\nBS CS State U 2018\nSKILLS\nPython Go"
    )
    pdf = _make_pdf(text)
    llm = FakeLLM(parse_obj=PARSE_OBJ, judge_obj=JUDGE_OBJ)
    result = score_pdf(pdf, llm, rubric, tiers)
    assert 0 <= result.scores.overall <= 100
    assert not result.scores.judge_unavailable
    assert result.placement.tier_id
    assert len(result.feedback) >= 1


def test_compare_two_resumes(rubric, tiers):
    text = (
        "Jane Dev jane@dev.io github.com/jane\nEXPERIENCE\nSWE 2020-2024\n"
        "Cut latency 40% saving $1M\nEDUCATION\nBS CS 2018\nSKILLS\nPython Go"
    )
    pdf = _make_pdf(text)
    llm = FakeLLM(parse_obj=PARSE_OBJ, judge_obj=JUDGE_OBJ)
    cmp = compare_pdfs(pdf, pdf, llm, rubric, tiers)
    assert cmp.overall_winner in ("a", "b", "tie")
    assert len(cmp.dimensions) == 8
    # identical inputs -> every dimension ties
    assert cmp.overall_winner == "tie"
    assert cmp.a_wins == 0 and cmp.b_wins == 0


def test_pipeline_judge_failure_falls_back(rubric, tiers):
    text = (
        "Jane Dev jane@dev.io github.com/jane\nEXPERIENCE\nSWE 2020-2024\n"
        "Cut latency 40%\nEDUCATION\nBS CS 2018\nSKILLS\nPython"
    )
    pdf = _make_pdf(text)
    llm = FakeLLM(parse_obj=PARSE_OBJ, judge_obj=None)  # judge raises
    result = score_pdf(pdf, llm, rubric, tiers)
    assert result.scores.judge_unavailable
    assert "judge_unavailable" in result.flags
    assert len(result.feedback) >= 1  # deterministic fallback feedback
