"""Typed pipeline exceptions mapped to HTTP responses in the API layer (plan §6)."""
from __future__ import annotations

from .models.schemas import ErrorCode


class PipelineError(Exception):
    """Expected, user-facing failure. Carries a typed code for the API to render."""

    def __init__(self, code: ErrorCode, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class NoTextExtracted(PipelineError):
    def __init__(self, message: str = "Could not extract text — upload a text-based PDF, not a scan/image."):
        super().__init__(ErrorCode.no_text_extracted, message)


class NotAResume(PipelineError):
    def __init__(self, message: str = "This file doesn't look like a resume."):
        super().__init__(ErrorCode.not_a_resume, message)
