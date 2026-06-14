# CV-Mogger

Upload a software/tech resume PDF → it gets parsed, scored, and placed in a benchmark
**tier** ("mogs Mid, loses to Senior"), with concrete feedback. Runs locally; scoring uses a
local LLM via [Ollama](https://ollama.com).

## Architecture

```
PDF → text extract (PyMuPDF/pdfplumber) → sanity gate → LLM structured parse (JSON)
    → scoring (deterministic 40% + LLM judge 60%, orthogonal dims) → tier placement → feedback
```

- **Deterministic dims** (objective): hygiene, completeness, density, quantification.
- **LLM judge dims** (subjective, band-anchored rubric): impact, clarity, seniority, relevance.
- **Tiers** calibrated from reference resumes in `backend/tests/fixtures/resumes/<tier>/`.
- LLM sits behind a swappable `LLMClient` interface (`OllamaClient` today, hosted API later).

Full plan: `~/.claude/plans/so-i-want-you-structured-hippo.md`.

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
- `backend/app/config/rubric.yaml` — weights, engine split, judge band descriptors.
- `backend/app/config/tiers.yaml` — tier bands + profiles (recalibrate via fixtures).
- Env (`CVMOG_*`): `CVMOG_OLLAMA_MODEL`, `CVMOG_OLLAMA_BASE_URL`, `CVMOG_LLM_PROVIDER`.

## Roadmap (phase 2)
1v1 head-to-head, domain picker, real-user leaderboard, accounts, hosted deployment.
