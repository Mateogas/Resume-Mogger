# CV-Mogger — Context & Future Work

Orientation for anyone (human or agent) picking up this codebase. Pairs with `CLAUDE.md` (how to
build/run) — this doc is **why** the system is shaped the way it is, the domain language, and what's
deliberately left to do.

---

## What this product actually is

A resume grader for **people trying to land software internships** (default), with a Job-mode toggle
for full-time. It parses a PDF, scores it, and places it in a meme **mog tier** relative to a chosen
**cohort**, with concrete feedback. The brainrot framing (CV-**Mogger**, mog tiers) is intentional —
the audience is Gen-Z students; the meme is the hook, the feedback underneath is real.

It is **not** a job-outcome predictor. Predicting "will this get hired" needs labeled hired/not data
(unavailable, biased, noisy) — explicitly rejected. Scoring is *relative quality within a cohort*,
not a probability of success.

---

## Domain language (use these words)

- **Cohort** — the target you're benchmarked against: `intern` (default) or `job`. The load-bearing
  axis. A resume is "good for an intern, weak for senior" simultaneously; cohort picks which lens.
- **Mog tier** — cohort-relative competitiveness band (NOT career seniority).
  - Intern ladder: `Mogged 💀 → Submogger → Mogger → Gigamogger`.
  - Job ladder (legacy): `new_grad → mid → senior → elite`.
- **Dimension** — a scored axis. Deterministic: hygiene, completeness, density, quantification.
  Judge: impact, clarity, seniority, relevance. Each owned by exactly ONE engine (orthogonal).
- **Engine** — `deterministic` (pure functions, no LLM) or `judge` (LLM, band-anchored). Blended by
  `engine_split`.
- **Band** — a scoring tier *within* a judge dimension (elite/strong/weak/absent), with a descriptor
  and, for intern, a few-shot `example:` line.
- **judge_guidance** — the per-cohort judge persona/calibration string in `rubric.yaml` (intern =
  early-career recruiter; job = strict FAANG committee). Replaced the old hardcoded prompt.
- **Verdict / mog** — head-to-head result vs each tier (`mogs` / `loses` / `matches`).

---

## How scoring flows (cohort-aware)

`cohort` enters at the API and threads down; the scoring **engines never branch on it** — they read
whatever dimensions the cohort's rubric defines.

```
API (cohort form field, default "intern")
  → pipeline.score_pdf(..., cohort)
     → load_rubric(cohort) / load_tiers(cohort)        # settings.py, cohort-keyed YAML
     → score_deterministic(..., cohort)                # completeness branches on cohort
     → judge_resume(...)  using rubric["judge_guidance"] + band examples
     → aggregate(...) by engine_split
     → place(...) → mog tier + verdicts
```

Key files: `app/api/routes.py`, `app/services/pipeline.py`, `app/services/scoring/{deterministic,
llm_judge,aggregate}.py`, `app/services/tiers.py`, `app/settings.py`, `app/config/{rubric,tiers}.yaml`.
Frontend cohort toggle: `frontend/src/App.jsx` (state `cohort`, distinct from `mode` = single/1v1).

**Why engines stay cohort-agnostic:** `aggregate._weighted` and `judge_resume` iterate the rubric's
dimension keys. So a cohort can change weights, band anchors, persona, even the dimension *set* —
all in YAML, no engine rewrite. This is the extensibility we deliberately bought.

---

## Decisions log (the "why", from the design grill)

1. **Intern = a target cohort, not a 5th output tier.** A resume can't get one verdict — "good for
   intern, bad for senior" are both true. Cohort = the lens you pick. → unifies with the future JD
   feature ("benchmark against X" generalizes intern-mode and JD-mode).
2. **Refactor current behavior into `job` cohort, unchanged.** The old system *is* job mode. Preserve
   it (uncalibrated, as-is); put all new calibration effort into intern. Zero regression risk.
3. **Fold, don't add dimensions.** GPA/coursework → `completeness`; org/leadership → fed to the judge
   prompt (qualitative, no dedicated score). Keeps the breakdown stable; same dimension names.
4. **Parse once, cohort-agnostic.** Extract everything (GPA, coursework, involvement, experience);
   cohort-scoped *scoring* decides what to weight. Job cohort simply ignores intern fields.
5. **Missing GPA is neutral, never penalized.** Strong applicants strategically omit a weak GPA.
6. **Per-cohort `judge_guidance`.** Without it, intern resumes would be graded against the hardcoded
   FAANG-senior bar — a correctness bug. Persona now lives in config.
7. **Intern weights are evidence-backed**, not guesses: projects critical (GitHub link near-mandatory),
   experience optional, GPA screened by ~63% of intern employers, coursework/involvement real
   differentiators, seniority not expected. (Sources: BeamJobs, Resume Worded, Indeed intern guides.)
8. **TF-IDF/similarity rejected for quality grading** (needs outcome labels) but parked for the JD
   feature, where lexical/semantic match actually fits.
9. **Deploy constraint**: free tier (~512MB RAM, Groq 12K TPM) → no local `torch`/sentence-transformers;
   prompt-side wins + lightweight deterministic scoring; embeddings (if any) via API later.

---

## Deferred backlog (future work, in rough priority)

### 1. Calibrate the cohorts
Bands in `tiers.yaml` are placeholders. Build the fixture corpus
(`tests/fixtures/resumes/<cohort>/<tier>/`, ~4 synthetic + ~2 MIT-GitHub real per tier — see
`SOURCES.md`), run `scripts/calibrate.py --cohort intern`, set `min_overall` from the suggested cut
points. Confirm real anchors land in their intended tier. Then repeat `--cohort job`.

### 2. Job-cohort polish
Job mode ships uncalibrated. Calibrate it (above) and optionally give it its own meme ladder
(pure config). Reuses all existing plumbing — config + data, no new code.

### 3. Targeted benchmarking — JD matching (the original "phase 2")
"Benchmark against a pasted job description" is the same machinery as cohorts. Plan:
- Optional `jd: str` field on `/resume/score`; new `app/services/scoring/relevance.py`.
- **v1 — TF-IDF cosine** (`scikit-learn`, tiny, deploy-safe): cosine(resume_text, jd_text) → 0-100
  `jd_match`; surface top JD keywords *missing* from the resume as feedback. This is the correct home
  for the original TF-IDF idea.
- **v2 — embeddings API** behind an `EmbeddingClient` protocol mirroring `LLMClient` (OpenAI
  `text-embedding-3-small` / Cohere / Jina — NOT local torch). Swap cosine source from lexical to
  semantic. Provider stays swappable via settings.

### 4. Judge consistency — self-consistency (lower priority)
Sample the judge N times (temp > 0), take per-dimension median. Add `CVMOG_JUDGE_SAMPLES` (default 1)
+ a temperature param on `LLMClient.complete_json`. **Cost-gated**: N>1 blows the Groq 12K-TPM free
tier (one judge call ≈ several K tokens) → realistically local-Ollama / paid-tier only.

### 5. Measurement (skipped so far, worth revisiting)
No drift baseline was captured. To prove judge changes help: run one resume through the judge ~10×,
measure per-dimension stddev (drift) before/after a change. Cheap script, big payoff for confidence.

---

## Known gaps / watch-outs

- **Windows console + emoji**: tier name `Mogged 💀` crashes `print()` under cp1252. JSON/API is fine
  (UTF-8); `calibrate.py` prints tier *ids*, not names, to dodge it. Don't `print()` tier names in CLI
  tools without `PYTHONIOENCODING=utf-8`.
- **Small-model extraction**: GPA/coursework/involvement extraction quality depends on the LLM. The
  parser has one validating retry; thin parses also send raw text to the judge. Spot-check new fields
  on real PDFs.
- **Rate limits**: inbound limiter is spam protection; the *real* quota guardrail is the outbound 429
  + retry-after backoff in `OpenAICompatibleClient`. Self-consistency (#4) would stress this.
- **`tiers.yaml` profiles** drive mog/lose verdicts via judge-dim averages — keep them coherent with
  the rubric when recalibrating.
