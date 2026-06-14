"""HTTP routes. Maps pipeline errors to typed responses (plan §6)."""
from __future__ import annotations

import logging

from fastapi import APIRouter, File, HTTPException, UploadFile

from ..errors import PipelineError
from ..models.schemas import (
    ApiError,
    ComparisonResult,
    ErrorCode,
    ParsedResume,
    ScoreResult,
)
from ..services.llm_client import get_llm_client
from ..services.parser import parse_resume
from ..services.pdf_extract import assert_looks_like_resume, extract_text
from ..services.pipeline import compare_pdfs, score_pdf
from ..settings import load_rubric, load_tiers

log = logging.getLogger(__name__)
router = APIRouter()


def _raise_typed(err: PipelineError):
    raise HTTPException(status_code=422, detail=ApiError(code=err.code, message=err.message).model_dump())


@router.post("/resume/score", response_model=ScoreResult)
async def score(file: UploadFile = File(...)) -> ScoreResult:
    data = await file.read()
    llm = get_llm_client()
    try:
        return score_pdf(data, llm, load_rubric(), load_tiers())
    except PipelineError as err:
        _raise_typed(err)
    except Exception as err:  # unexpected
        log.exception("scoring failed")
        raise HTTPException(
            status_code=500,
            detail=ApiError(code=ErrorCode.internal, message=str(err)).model_dump(),
        )


@router.post("/resume/compare", response_model=ComparisonResult)
async def compare(
    file_a: UploadFile = File(...), file_b: UploadFile = File(...)
) -> ComparisonResult:
    """1v1: score two resumes head-to-head."""
    data_a = await file_a.read()
    data_b = await file_b.read()
    llm = get_llm_client()
    try:
        return compare_pdfs(data_a, data_b, llm, load_rubric(), load_tiers())
    except PipelineError as err:
        _raise_typed(err)
    except Exception as err:
        log.exception("comparison failed")
        raise HTTPException(
            status_code=500,
            detail=ApiError(code=ErrorCode.internal, message=str(err)).model_dump(),
        )


@router.post("/resume/parse", response_model=ParsedResume)
async def parse(file: UploadFile = File(...)) -> ParsedResume:
    """Parse-only, for debugging."""
    data = await file.read()
    llm = get_llm_client()
    try:
        extracted = extract_text(data)
        assert_looks_like_resume(extracted.text)
        return parse_resume(extracted.text, llm)
    except PipelineError as err:
        _raise_typed(err)


@router.get("/tiers")
async def tiers() -> list[dict]:
    return load_tiers()
