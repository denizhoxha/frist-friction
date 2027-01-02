# Stage contracts

This is an ICM-inspired context and artifact map, not an execution engine.
Python remains the sole workflow orchestrator and SQLite remains the source
of truth for durable state.

Each stage contract uses four parts: Inputs, Process, Outputs, and Check.
Keep stage instructions concise; put stable shared rules in `_shared/`.
Run artifacts remain in the existing `data/` and `content/` locations.

| Stage | Contract | Runtime owner |
|---|---|---|
| Research | [01-research](01-research/CONTEXT.md) | `pipeline/research.py` |
| Correlate | [02-correlate](02-correlate/CONTEXT.md) | `pipeline/research.py` |
| Write | [03-write](03-write/CONTEXT.md) | `pipeline/draft.py` |
| Edit | [04-edit](04-edit/CONTEXT.md) | `pipeline/draft.py` + `pipeline/research.py` |
| Revise | [05-revise](05-revise/CONTEXT.md) | `pipeline/draft.py` |
| Verify | [06-verify](06-verify/CONTEXT.md) | `pipeline/verify_draft.py` |
| Release | [07-release](07-release/CONTEXT.md) | `pipeline/run_cycle.py` and publisher scripts |

`AGENTS.md` is the repository entry point. Shared editorial rules live in
[`_shared/EDITORIAL-CONTRACT.md`](../_shared/EDITORIAL-CONTRACT.md).
Do not add a second scheduler, routing authority, or state store.
