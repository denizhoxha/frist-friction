# Shared editorial contract

Persona-specific voice remains in `agents/_personas/`; this document defines
cross-stage interfaces.

## Evidence
- Every factual claim in a Dispatch must trace to a fetched source.
- Research findings carry claims and source URLs; include excerpts and explicit
  support/limitation fields when present in the research artifact.
- Missing excerpts remain explicitly missing. Never synthesize quotations or
  evidence from model memory.
- The Writer narrows or omits claims unsupported by supplied evidence.
- Deterministic verification remains independent of model judgment.

## Editor
- Seven axes: news, correlation, value, freshness, prose, claims, clarity.
- Each axis is an integer 0–2; total is 0–14 and equals the axis sum.
- `publish` requires at least 12/14; `reject` is required below 12/14.
- JSON includes score, verdict, reason, axis_scores, title, fixes, and notes.
- API errors, malformed JSON, and schema violations are execution failures,
  never editorial rejections.

## Failure semantics
- Transient Writer revision and Editor failures receive bounded retries.
- If the Editor or revision remains unavailable, preserve the current draft in
  `content/pending-review/`. A later matching research cycle resumes it.
- A valid Editor rejection follows the bounded revision policy and, if still
  rejected, is archived in `content/rejected/`.
- Python owns retries and transitions. SQLite owns durable state; files are
  inspectable artifacts, not a competing state machine.
