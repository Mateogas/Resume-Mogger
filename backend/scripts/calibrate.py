"""Calibration helper: score every fixture for a cohort and suggest tier bands.

Reads tests/fixtures/resumes/<cohort>/<tier>/*.txt, runs each through the scoring stages
(skipping PDF extraction — fixtures are plain text), and prints the per-intended-tier `overall`
distribution plus suggested `min_overall` cut points. Output is ADVISORY — a human edits
tiers.yaml from it.

Run against LOCAL Ollama (not Groq) to avoid burning the hosted quota:
    cd backend
    .venv/Scripts/python -m scripts.calibrate --cohort intern

Requires Ollama running with the configured model pulled.
"""
from __future__ import annotations

import argparse
import statistics
from collections import defaultdict
from pathlib import Path

from app.services.llm_client import get_llm_client
from app.services.parser import parse_resume
from app.services.scoring.aggregate import aggregate
from app.services.scoring.deterministic import score_deterministic
from app.services.scoring.llm_judge import judge_resume
from app.services.tiers import place
from app.settings import load_rubric, load_tiers

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "resumes"


def score_text(text: str, cohort: str, rubric: dict, tiers: list[dict]) -> tuple[float, str]:
    """Score a plain-text resume; return (overall, placed_tier_id)."""
    llm = get_llm_client()
    parsed = parse_resume(text, llm)
    det = score_deterministic(parsed, text, page_count=1, cohort=cohort)
    try:
        judge, _ = judge_resume(parsed, text, rubric, llm)
    except Exception as err:  # judge down -> deterministic-only, like the real pipeline
        print(f"    (judge failed, deterministic-only: {err})")
        judge = []
    scores = aggregate(det, judge, rubric)
    placed = place(scores, tiers)
    return scores.overall, placed.tier_id


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort", default="intern", choices=["intern", "job"])
    args = ap.parse_args()

    rubric = load_rubric(args.cohort)
    tiers = load_tiers(args.cohort)
    root = FIXTURES / args.cohort
    if not root.exists():
        raise SystemExit(f"No fixtures at {root} — add <tier>/*.txt files first.")

    by_tier: dict[str, list[float]] = defaultdict(list)
    misplaced: list[str] = []

    for tier_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        intended = tier_dir.name
        for fx in sorted(tier_dir.glob("*.txt")):
            overall, placed = score_text(fx.read_text(encoding="utf-8"), args.cohort, rubric, tiers)
            by_tier[intended].append(overall)
            flag = "" if placed == intended else f"  !! placed={placed}"
            print(f"  [{intended}] {fx.name}: overall={overall:.1f}{flag}")
            if placed != intended:
                misplaced.append(f"{intended}/{fx.name} -> {placed}")

    print("\n=== Per-intended-tier overall distribution ===")
    order = [t["id"] for t in sorted(tiers, key=lambda t: t["min_overall"])]
    for tid in order:
        vals = by_tier.get(tid, [])
        if not vals:
            print(f"  {tid}: (no fixtures)")
            continue
        lo, hi = min(vals), max(vals)
        mean = statistics.mean(vals)
        print(f"  {tid}: n={len(vals)} min={lo:.1f} mean={mean:.1f} max={hi:.1f}")

    print("\n=== Suggested min_overall (midpoint between adjacent tier means) ===")
    means = [(tid, statistics.mean(by_tier[tid])) for tid in order if by_tier.get(tid)]
    print(f"  {means[0][0]}: 0")
    for (_, lo_mean), (tid, hi_mean) in zip(means, means[1:]):
        print(f"  {tid}: {(lo_mean + hi_mean) / 2:.0f}")

    if misplaced:
        print("\n!! Fixtures landing in the wrong tier (recalibrate bands):")
        for m in misplaced:
            print(f"   {m}")


if __name__ == "__main__":
    main()
