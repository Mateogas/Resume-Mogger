"""PDF -> raw text. PyMuPDF primary, pdfplumber fallback, quality + resume sanity checks."""
from __future__ import annotations

import io
import re
from dataclasses import dataclass

import fitz  # PyMuPDF
import pdfplumber
import pymupdf4llm

from ..errors import NoTextExtracted, NotAResume

# A page with almost no extractable text is likely a scan/image.
_MIN_CHARS = 80

# Resume-ish signals for the cheap pre-LLM sanity gate (plan §2).
_SECTION_WORDS = (
    "experience",
    "education",
    "skills",
    "projects",
    "work",
    "employment",
    "summary",
)
_DATE_RE = re.compile(r"\b(19|20)\d{2}\b")
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


@dataclass
class ExtractResult:
    text: str
    page_count: int


def _extract_pymupdf(data: bytes) -> ExtractResult:
    """Extract as Markdown (preserves headings/bullets) so the LLM parses structure better."""
    with fitz.open(stream=data, filetype="pdf") as doc:
        md = pymupdf4llm.to_markdown(doc, show_progress=False)
        return ExtractResult(md.strip(), doc.page_count)


def _extract_pdfplumber(data: bytes) -> ExtractResult:
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        pages = [(p.extract_text() or "") for p in pdf.pages]
        return ExtractResult("\n".join(pages).strip(), len(pdf.pages))


def extract_text(data: bytes) -> ExtractResult:
    """Extract resume text. Raises NoTextExtracted for scans/empty PDFs.

    Tries PyMuPDF first (fast, good reading order); falls back to pdfplumber when the
    primary yields too little text (multi-column / odd layouts).
    """
    try:
        primary = _extract_pymupdf(data)
    except Exception:
        primary = ExtractResult("", 0)

    result = primary
    if len(primary.text) < _MIN_CHARS:
        try:
            fallback = _extract_pdfplumber(data)
            if len(fallback.text) > len(primary.text):
                result = fallback
        except Exception:
            pass

    if len(result.text) < _MIN_CHARS:
        raise NoTextExtracted()
    return result


def assert_looks_like_resume(text: str) -> None:
    """Cheap gate before spending an LLM call. Raises NotAResume on failure (plan §2)."""
    low = text.lower()
    section_hits = sum(1 for w in _SECTION_WORDS if w in low)
    has_date = bool(_DATE_RE.search(text))
    has_contact = bool(_EMAIL_RE.search(text)) or "linkedin" in low or "github" in low
    # Need at least two distinct resume signals to proceed.
    signals = (section_hits >= 1) + has_date + has_contact
    if signals < 2:
        raise NotAResume()
