"""Shared test fixtures: a FakeLLM (no running model needed) + sample resume."""
from __future__ import annotations

import pytest

from app.models.schemas import (
    Contact,
    Education,
    Experience,
    ParsedResume,
    Project,
)
from app.settings import load_rubric, load_tiers


class FakeLLM:
    """Returns canned JSON based on the system prompt — distinguishes parse vs judge."""

    def __init__(self, parse_obj: dict | None = None, judge_obj: dict | None = None):
        self.parse_obj = parse_obj
        self.judge_obj = judge_obj
        self.calls: list[str] = []

    def complete_json(self, system: str, prompt: str) -> dict:
        self.calls.append(system)
        if "extract structured data" in system.lower():
            if self.parse_obj is None:
                raise ValueError("no parse_obj configured")
            return self.parse_obj
        # judge
        if self.judge_obj is None:
            raise ValueError("judge unavailable")
        return self.judge_obj


@pytest.fixture
def rubric() -> dict:
    return load_rubric()


@pytest.fixture
def tiers() -> list[dict]:
    return load_tiers()


@pytest.fixture
def strong_resume() -> ParsedResume:
    return ParsedResume(
        contact=Contact(name="Jane Dev", email="jane@dev.io", links=["github.com/jane"]),
        summary="Senior backend engineer.",
        experience=[
            Experience(
                title="Senior SWE",
                company="BigCo",
                start="2020",
                end="2024",
                bullets=[
                    "Cut p99 latency 40% by redesigning the caching layer, saving $1.2M/yr.",
                    "Led a team of 5 to ship a payments service handling 2M req/day.",
                    "Reduced deploy time from 30m to 4m via CI pipeline rework.",
                ],
            )
        ],
        education=[Education(degree="BS CS", school="State U", end="2018")],
        skills=["Python", "Go", "Kubernetes", "PostgreSQL"],
        projects=[Project(name="OSS lib", bullets=["1k GitHub stars."])],
    )


@pytest.fixture
def weak_resume() -> ParsedResume:
    return ParsedResume(
        contact=Contact(name="Sam Grad"),
        experience=[
            Experience(
                title="Intern",
                bullets=["Helped with tasks.", "Worked on the website."],
            )
        ],
        skills=["HTML"],
    )
