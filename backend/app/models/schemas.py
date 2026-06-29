"""Pydantic models: parsed resume, scores, tier placement, API result + errors."""
from __future__ import annotations

from enum import Enum
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, Field, model_validator


def _none_to_list(v):
    """Small LLMs often emit null instead of []. Coerce so parsing stays robust."""
    return [] if v is None else v


ListStr = Annotated[list[str], BeforeValidator(_none_to_list)]


# ---------- Parsed resume (the "ingestible format") ----------
class Contact(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    links: ListStr = Field(default_factory=list)  # github, linkedin, portfolio


class Experience(BaseModel):
    title: str | None = None
    company: str | None = None
    start: str | None = None
    end: str | None = None
    bullets: ListStr = Field(default_factory=list)


class Education(BaseModel):
    degree: str | None = None
    school: str | None = None
    start: str | None = None
    end: str | None = None
    gpa: str | None = None           # string, not float — resumes write "3.8/4.0", "First Class"
    coursework: ListStr = Field(default_factory=list)


class Project(BaseModel):
    name: str | None = None
    bullets: ListStr = Field(default_factory=list)


class Involvement(BaseModel):
    """Org/leadership/extracurricular signal — an intern differentiator (clubs, hackathons, ACM)."""
    org: str | None = None
    role: str | None = None
    bullets: ListStr = Field(default_factory=list)


class ParsedResume(BaseModel):
    contact: Contact = Field(default_factory=Contact)
    summary: str | None = None
    experience: list[Experience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    skills: ListStr = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    involvement: list[Involvement] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _coerce_nulls(cls, data):
        """Coerce null containers (and null contact) from sloppy LLM output."""
        if isinstance(data, dict):
            if data.get("contact") is None:
                data["contact"] = {}
            for key in ("experience", "education", "projects", "involvement"):
                if data.get(key) is None:
                    data[key] = []
        return data


# ---------- Scores ----------
class Engine(str, Enum):
    deterministic = "deterministic"
    judge = "judge"


class DimensionScore(BaseModel):
    dimension: str
    score: float = Field(ge=0, le=100)
    engine: Engine
    band: str | None = None          # judge dims: which rubric band matched
    evidence: str | None = None      # judge dims: cited resume line
    detail: str | None = None        # deterministic dims: how it was computed


class ScoreBreakdown(BaseModel):
    overall: float = Field(ge=0, le=100)
    dimensions: list[DimensionScore]
    judge_unavailable: bool = False  # True when judge failed -> deterministic-only score


# ---------- Tier placement ----------
class TierVerdict(BaseModel):
    tier_id: str
    tier_name: str
    result: str  # "mogs" | "loses" | "matches"


class TierPlacement(BaseModel):
    tier_id: str
    tier_name: str
    blurb: str
    verdicts: list[TierVerdict]  # head-to-head vs every tier


# ---------- API result ----------
class ScoreResult(BaseModel):
    parsed: ParsedResume
    scores: ScoreBreakdown
    placement: TierPlacement
    feedback: list[str]
    flags: list[str] = Field(default_factory=list)


# ---------- 1v1 comparison ----------
class DimensionComparison(BaseModel):
    dimension: str
    a_score: float
    b_score: float
    winner: str  # "a" | "b" | "tie"


class ComparisonResult(BaseModel):
    a: ScoreResult
    b: ScoreResult
    dimensions: list[DimensionComparison]
    a_wins: int   # per-dimension tally
    b_wins: int
    overall_winner: str  # "a" | "b" | "tie" — decided by overall score


# ---------- Typed errors (failure contract, plan §6) ----------
class ErrorCode(str, Enum):
    no_text_extracted = "no_text_extracted"
    not_a_resume = "not_a_resume"
    too_large = "too_large"
    rate_limited = "rate_limited"
    internal = "internal"


class ApiError(BaseModel):
    code: ErrorCode
    message: str
