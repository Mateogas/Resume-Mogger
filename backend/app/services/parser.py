"""Raw text -> structured ParsedResume via the LLM, with one validating retry."""
from __future__ import annotations

from pydantic import ValidationError

from ..models.schemas import ParsedResume
from .llm_client import LLMClient

_SYSTEM = (
    "You extract structured data from software/tech resumes. "
    "Return ONLY JSON matching the requested schema. Do not invent facts; "
    "use null or empty arrays for anything missing."
)

_SCHEMA_HINT = """Return JSON with this exact shape:
{
  "contact": {"name": str|null, "email": str|null, "phone": str|null, "links": [str]},
  "summary": str|null,
  "experience": [{"title": str|null, "company": str|null, "start": str|null, "end": str|null, "bullets": [str]}],
  "education": [{"degree": str|null, "school": str|null, "start": str|null, "end": str|null}],
  "skills": [str],
  "projects": [{"name": str|null, "bullets": [str]}]
}"""


def parse_resume(text: str, llm: LLMClient) -> ParsedResume:
    """Parse resume text into ParsedResume. Retries once feeding back the validation error.

    Raises ValidationError / json errors if both attempts fail — caller decides fallback.
    """
    prompt = f"{_SCHEMA_HINT}\n\nResume (Markdown):\n'''\n{text}\n'''"
    last_err: Exception | None = None

    for attempt in range(2):
        try:
            raw = llm.complete_json(_SYSTEM, prompt)
            return ParsedResume.model_validate(raw)
        except (ValidationError, ValueError, KeyError) as err:
            last_err = err
            prompt = (
                f"{_SCHEMA_HINT}\n\nYour previous output was invalid: {err}\n"
                f"Return corrected JSON only.\n\nResume text:\n'''\n{text}\n'''"
            )

    assert last_err is not None
    raise last_err
