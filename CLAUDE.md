# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Upload a software/tech resume PDF → parse → score → place in a **mog tier** relative to a chosen
**cohort** (`intern` default / `job`), with concrete feedback. Built for internship-seekers; the
brainrot framing is intentional (audience = students). Backend = FastAPI + Python; frontend =
React/Vite. Scoring uses an LLM behind a swappable client (local Ollama default, or any
OpenAI-compatible hosted API). Domain language, decisions, and the deferred backlog live in
`docs/CONTEXT.md`.

## Commands

Backend (from `backend/`, venv at `.venv/`):
```bash
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m uvicorn app.main:app --reload     # serve on :8000
.venv/Scripts/python -m pytest                            # all tests (LLM mocked; no Ollama)
.venv/Scripts/python -m pytest tests/test_aggregate_tiers.py::test_name -v   # single test
```

Local LLM (only needed to score real PDFs, not for tests):
```bash
ollama pull qwen2.5:7b-instruct && ollama serve
```

Frontend (from `frontend/`):
```bash
npm install
npm run dev        # :5173, proxies /api -> :8000
npm run build
```

## Pipeline (the core flow)

`services/pipeline.py` orchestrates, every stage is a separate module:

```
PDF bytes
 → extract_text         (pdf_extract.py: PyMuPDF→markdown, pdfplumber fallback)
 → assert_looks_like_resume  (cheap pre-LLM sanity gate, needs ≥2 resume signals)
 → parse_resume         (parser.py: LLM → ParsedResume JSON, 1 validating retry)
 → score_deterministic  (scoring/deterministic.py: objective dims, pure functions)
 → judge_resume         (scoring/llm_judge.py: subjective dims, band-anchored rubric)
 → aggregate            (scoring/aggregate.py: blend by engine_split)
 → place                (tiers.py: tier placement + per-tier mog/lose verdicts)
 → ScoreResult
```

Endpoints (`api/routes.py`): `POST /resume/score`, `POST /resume/compare` (1v1),
`POST /resume/parse` (debug, parse-only), `GET /tiers`, `GET /health`.

## Scoring model — the load-bearing design

Two engines, **orthogonal**: each dimension is scored by exactly ONE engine, never both.
- **Deterministic** (objective, ~30% via `engine_split`): hygiene, completeness, density,
  quantification. Pure functions over `ParsedResume` — fully unit-testable, no LLM.
- **LLM judge** (subjective, ~70%): impact, clarity, seniority, relevance. Scored against
  band descriptors in the rubric (model maps resume to a band, not a free-form vibe).

`aggregate` normalizes within each engine by per-dimension weights, then blends by
`engine_split`. **If the judge fails, the pipeline degrades to deterministic-only** (sets
`judge_unavailable` flag + deterministic fallback feedback) rather than erroring — see the
try/except in `score_pdf`.

## Cohorts — the load-bearing axis

Scoring is **cohort-relative**: the caller picks a target, and the resume is benchmarked against
that cohort, not one absolute ladder. Two cohorts today:
- **`intern`** (default) — the product's real audience. Weights projects/skills/academics up,
  `seniority` down; `completeness` lets projects substitute for experience and folds in GPA/
  coursework; mog-tier ladder (`Mogged → Submogger → Mogger → Gigamogger`).
- **`job`** — the original career-seniority scoring (`new_grad → mid → senior → elite`),
  preserved unchanged and **uncalibrated**.

`cohort` threads from the API (`/resume/score` + `/resume/compare` form field, default `intern`;
`/tiers?cohort=`) → `pipeline.score_pdf(..., cohort)` → `load_rubric(cohort)`/`load_tiers(cohort)`
and `score_deterministic(..., cohort)`. The scoring **engines are cohort-agnostic** — they iterate
whatever dimension keys the rubric defines, so a cohort can carry different weights *and* a different
judge persona (`judge_guidance`) without code changes. Frontend has an Intern/Job toggle (state
named `cohort`, distinct from `mode` = single/1v1).

## Config lives in YAML, not code

Recalibrate scoring without touching Python. Both files are **cohort-keyed** (top-level `intern:` /
`job:`):
- `app/config/rubric.yaml` — per-cohort engine_split, weights, `judge_guidance` persona, and
  band descriptors (intern bands carry few-shot `example:` lines interleaved into the judge prompt).
- `app/config/tiers.yaml` — per-cohort tier bands (`min_overall`) + profiles. **Bands are
  placeholders**, recalibrated from `tests/fixtures/resumes/<cohort>/<tier>/` via
  `scripts/calibrate.py` (run against local Ollama; prints suggested cut points). See
  `tests/fixtures/resumes/SOURCES.md` for the commit-only-redistributable data rule.

`load_rubric(cohort)` / `load_tiers(cohort)` (`settings.py`, default `intern`) read a YAML cached via
`@lru_cache` on the file, so changing YAML needs a process restart.

## LLM client abstraction

`services/llm_client.py`: `LLMClient` is a `Protocol` with one method `complete_json`.
Parser and judge depend ONLY on this — to swap providers, add an impl and flip
`CVMOG_LLM_PROVIDER`, no change to scoring/parsing code. Two impls today: `OllamaClient`
(local) and `OpenAICompatibleClient` (Groq/xAI/Together/OpenRouter/OpenAI). Both force JSON
output + temperature 0. The OpenAI-compatible client backs off on provider 429s using the
`retry-after` header — this outbound backoff is the *real* guardrail against token quotas;
the inbound rate limiter is just spam protection.

## Settings & env

All env vars are prefixed `CVMOG_` (`settings.py`, pydantic-settings, reads `backend/.env`).
Key ones: `CVMOG_LLM_PROVIDER` (`ollama` | `openai_compatible`), `CVMOG_OLLAMA_MODEL`,
`CVMOG_API_KEY`, `CVMOG_LLM_MODEL`, `CVMOG_CORS_ORIGINS` (comma-separated).

## Errors are typed end-to-end

`errors.py` defines `PipelineError` subclasses (`NoTextExtracted`, `NotAResume`) carrying an
`ErrorCode`. Routes map these to HTTP 422 as `{ detail: { code, message } }`; the frontend
(`src/api.js`) reads that exact shape. Add new user-facing failures as `PipelineError`
subclasses so they render typed instead of leaking as 500s.

## Tests

Tests mock the LLM via `FakeLLM` in `tests/conftest.py` (canned parse vs judge JSON, keyed
off the system prompt) — no Ollama/network needed. Fixtures `strong_resume` / `weak_resume`
plus real `rubric` / `tiers` from YAML. Deterministic scoring is the most directly testable
layer; assert on it without any LLM.
