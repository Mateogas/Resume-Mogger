"""HTTP routes. Maps pipeline errors to typed responses (plan §6)."""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from ..errors import PipelineError
from ..models.schemas import (
    ApiError,
    ComparisonResult,
    ErrorCode,
    ParsedResume,
    ScoreResult,
)
from ..ratelimit import rate_limit
from ..services.llm_client import get_llm_client
from ..services.parser import parse_resume
from ..services.pdf_extract import assert_looks_like_resume, extract_text
from ..services.pipeline import compare_pdfs, score_pdf
from ..settings import get_settings, load_rubric, load_tiers

log = logging.getLogger(__name__)
router = APIRouter()


def _raise_typed(err: PipelineError):
    raise HTTPException(status_code=422, detail=ApiError(code=err.code, message=err.message).model_dump())


async def _read_capped(file: UploadFile) -> bytes:
    """Read an upload, rejecting anything over the configured size cap."""
    data = await file.read()
    if len(data) > get_settings().max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=ApiError(code=ErrorCode.too_large, message="File too large (max 5 MB).").model_dump(),
        )
    return data


_COHORTS = {"intern", "job"}


def _validate_cohort(cohort: str) -> str:
    if cohort not in _COHORTS:
        raise HTTPException(
            status_code=422,
            detail=ApiError(code=ErrorCode.internal, message=f"Unknown cohort: {cohort}").model_dump(),
        )
    return cohort


@router.post("/resume/score", response_model=ScoreResult, dependencies=[Depends(rate_limit)])
async def score(file: UploadFile = File(...), cohort: str = Form("intern")) -> ScoreResult:
    _validate_cohort(cohort)
    data = await _read_capped(file)
    llm = get_llm_client()
    try:
        return score_pdf(data, llm, load_rubric(cohort), load_tiers(cohort), cohort)
    except PipelineError as err:
        _raise_typed(err)
    except Exception as err:  # unexpected
        log.exception("scoring failed")
        raise HTTPException(
            status_code=500,
            detail=ApiError(code=ErrorCode.internal, message=str(err)).model_dump(),
        )


@router.post("/resume/compare", response_model=ComparisonResult, dependencies=[Depends(rate_limit)])
async def compare(
    file_a: UploadFile = File(...), file_b: UploadFile = File(...), cohort: str = Form("intern")
) -> ComparisonResult:
    """1v1: score two resumes head-to-head."""
    _validate_cohort(cohort)
    data_a = await _read_capped(file_a)
    data_b = await _read_capped(file_b)
    llm = get_llm_client()
    try:
        return compare_pdfs(data_a, data_b, llm, load_rubric(cohort), load_tiers(cohort), cohort)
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
async def tiers(cohort: str = "intern") -> list[dict]:
    _validate_cohort(cohort)
    return load_tiers(cohort)
