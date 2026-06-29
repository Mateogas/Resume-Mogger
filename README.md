# CV-Mogger

Upload a software/tech resume PDF → it gets parsed, scored, and placed in a benchmark **tier**
relative to a **target cohort** you pick, with concrete feedback. Built for people chasing
**internships** (default), with a **Job** toggle for full-time. Runs locally; scoring uses a local
LLM via [Ollama](https://ollama.com) or any OpenAI-compatible API.

## Architecture

```
PDF → text extract (PyMuPDF/pdfplumber) → sanity gate → LLM structured parse (JSON)
    → cohort-scoped scoring (deterministic + LLM judge, orthogonal dims) → mog-tier placement → feedback
```

- **Cohort-relative**: you're benchmarked against a chosen cohort, not one absolute ladder.
  - `intern` (default) — projects/skills/academics weighted up, seniority down; mog ladder
    `Mogged → Submogger → Mogger → Gigamogger`.
  - `job` — original career-seniority scoring (`new_grad → mid → senior → elite`).
- **Deterministic dims** (objective): hygiene, completeness (intern: projects sub for experience +
  GPA/coursework fold), density, quantification.
- **LLM judge dims** (subjective, band-anchored, per-cohort persona + few-shot anchors): impact,
  clarity, seniority, relevance.
- **Tiers** recalibrated per cohort from `backend/tests/fixtures/resumes/<cohort>/<tier>/`.
- LLM sits behind a swappable `LLMClient` interface (`OllamaClient` / `OpenAICompatibleClient`).

See **[`docs/CONTEXT.md`](docs/CONTEXT.md)** for domain language, design decisions, and the
deferred-work backlog.

## Run

### Backend
```bash
cd backend
py -3 -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # (Scripts/activate on Windows)
# needs Ollama running + model pulled:
ollama pull qwen2.5:7b-instruct
ollama serve
.venv/Scripts/python -m uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 (proxies /api -> :8000)
```

### Tests
```bash
cd backend
.venv/Scripts/python -m pytest        # LLM is mocked; no Ollama needed
```

## Config (no code change needed)
Both config files are **cohort-keyed** (`intern:` / `job:` at the top level):
- `backend/app/config/rubric.yaml` — per-cohort weights, engine split, `judge_guidance` persona,
  band descriptors (intern bands carry few-shot `example:` anchors).
- `backend/app/config/tiers.yaml` — per-cohort tier bands + profiles.
- Env (`CVMOG_*`): `CVMOG_OLLAMA_MODEL`, `CVMOG_OLLAMA_BASE_URL`, `CVMOG_LLM_PROVIDER`.

## Calibrate tier bands
Bands are placeholders until recalibrated. Run fixtures through the pipeline against local Ollama and
get suggested cut points:
```bash
cd backend
.venv/Scripts/python -m scripts.calibrate --cohort intern
```
Then edit `min_overall` in `tiers.yaml`. See `backend/tests/fixtures/resumes/SOURCES.md` for the
data-sourcing + licensing rules (commit only redistributable resumes).

## Roadmap
Next: calibrate job cohort, then **targeted benchmarking** (paste a job description → score against
it). Backlog + rationale in [`docs/CONTEXT.md`](docs/CONTEXT.md).
