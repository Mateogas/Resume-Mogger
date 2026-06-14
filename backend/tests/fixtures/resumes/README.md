# Reference resumes (calibration + regression + phase-2 1v1 seed)

One subfolder per tier: `new_grad/`, `mid/`, `senior/`, `elite/`.

**Sources (plan §4):**
- **Synthetic bulk** — ~4 resumes/tier generated from explicit per-tier specs, using a
  *different* model/prompt than the judge (avoid circularity).
- **Real anchors** — ~2–3 anonymized public samples/tier (r/EngineeringResumes graded
  examples, levels.fyi / sample galleries) to confirm synthetic bands haven't drifted.

**Calibration pass (Verification step 2):** run every fixture through the pipeline, then set
`app/config/tiers.yaml` `min_overall` bands from the resulting score distributions. Confirm the
real anchors land in their expected tier.

Store PDFs as `<tier>/<id>.pdf`. Text-only `.txt` fixtures are fine for unit tests that skip
PDF extraction.
