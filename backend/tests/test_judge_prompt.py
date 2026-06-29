from app.models.schemas import Contact, Experience, ParsedResume
from app.services.scoring.llm_judge import _build_prompt, _parse_is_thin
from app.settings import load_rubric


def _good_resume():
    return ParsedResume(
        contact=Contact(email="a@b.io"),
        experience=[
            Experience(
                title="SWE",
                bullets=[
                    "Cut p99 latency 40% by redesigning the caching layer.",
                    "Led a team of 5 shipping a payments service at scale.",
                ],
            )
        ],
        skills=["Python", "Go"],
    )


def test_full_parse_omits_raw_text():
    r = _good_resume()
    # Realistic raw markdown ~ same length as the content the parser captured.
    raw = (
        "# SWE\n"
        "- Cut p99 latency 40% by redesigning the caching layer.\n"
        "- Led a team of 5 shipping a payments service at scale.\n"
        "Skills: Python, Go\n"
    )
    assert _parse_is_thin(r, raw) is False
    prompt = _build_prompt(r, raw, load_rubric(), include_raw=_parse_is_thin(r, raw))
    assert "Raw resume text" not in prompt  # duplication dropped


def test_thin_parse_includes_raw_text():
    empty = ParsedResume()  # no bullets at all
    long_raw = "x" * 2000
    assert _parse_is_thin(empty, long_raw) is True
    prompt = _build_prompt(empty, long_raw, load_rubric(), include_raw=True)
    assert "Raw resume text" in prompt


def test_thin_when_parser_dropped_content():
    r = _good_resume()
    huge_raw = "lots of detail " * 500  # parsed captured << source
    assert _parse_is_thin(r, huge_raw) is True


def test_intern_rubric_injects_fewshot_examples():
    """Intern judge bands carry concrete `example:` anchors that must reach the prompt."""
    r = _good_resume()
    prompt = _build_prompt(r, "raw", load_rubric("intern"), include_raw=False)
    assert "example:" in prompt  # few-shot anchors interleaved under bands


def test_involvement_reaches_prompt():
    """Org/leadership is fed to the judge via the serialized resume JSON."""
    from app.models.schemas import Involvement

    r = _good_resume()
    r.involvement = [Involvement(org="ACM", role="President", bullets=["Ran a 200-person hackathon."])]
    prompt = _build_prompt(r, "raw", load_rubric("intern"), include_raw=False)
    assert "ACM" in prompt and "hackathon" in prompt
