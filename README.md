# first-friction — AI signals newsletter

A curated AI newsletter built on **correlation**, not just aggregation. The pipeline
collects public signals, identifies what is genuinely new, researches candidate
stories, and turns approved material into Dispatches.

## Pipeline

The scheduled entry point is `pipeline/run_cycle.py`. It runs a tier-specific
cycle through explicit stages:

```text
Collect → Scout → Research → Correlate → Draft → Gate → Release
```

| Stage | Responsibility |
|---|---|
| **Collect** | Pull public RSS/arXiv feeds, normalize and deduplicate signals, and update the signal pool. |
| **Scout** | Compare the pool with the story ledger; keep new signals, meaningful updates, and extensions. Scout currently runs inside `pipeline/research.py`. |
| **Research** | Deep-research the selected signals and preserve a tier-specific verdict artifact. |
| **Correlate** | Decide whether the evidence supports a new story, a continuation, a digest, or no Dispatch. |
| **Draft** | The Writer produces the Dispatch; the Editor judges the written draft and can request bounded revisions. Both `story` and `digest` verdicts enter this stage. |
| **Gate** | Run deterministic draft verification. Passing drafts move to `content/published/`; failures move to `content/quarantine/`. |
| **Release** | Prepare Buttondown drafts and synchronize approved Dispatches to Ghost. Sending the Buttondown email remains manual. |

The `render` stage is retained as a no-op for compatibility; the handcrafted
static site has been sunset and Ghost is the current site publishing channel.

## Running the pipeline

Run a free-tier cycle:

```bash
python3 pipeline/run_cycle.py free
```

Run a paid-tier cycle:

```bash
python3 pipeline/run_cycle.py paid
```

Run the limited collection/scout path without research, drafting, or release:

```bash
python3 pipeline/run_cycle.py free --dry-run
```

Run the regression tests:

```bash
python3 -m unittest discover -s tests
```

The scheduler should invoke `pipeline/run_cycle.py`; `cycle.sh` is retained
as a thin compatibility shim for manual use. The cycle runner owns stage order,
single-instance locking, skip decisions, and recovery/resume behavior.

## State and artifacts

- **SQLite (`data/*.db`)** — authoritative structured state, including runs and
  the story ledger.
- **Filesystem artifacts** — inspectable inputs and outputs passed between
  stages. Research snapshots are tier-specific:
  - `data/research-free-latest.json`
  - `data/research-paid-latest.json`
- **`data/candidates.json`** — derived export of the collected signal pool;
  SQLite remains the source of truth.
- **`content/drafts/`** — drafts awaiting the verification gate.
- **`content/published/`** — drafts that passed verification.
- **`content/quarantine/`** — drafts that failed deterministic verification.
- **`content/rejected/`** — drafts rejected by the editorial process.
- **`content/pending-review/`** — drafts preserved after transient Writer/Editor failures and retried on a later matching cycle.
- **`data/cycle-events.jsonl`** — stage-transition event trail, including
  artifact identity used when deciding whether research can be resumed.
- **`data/draft-events.jsonl`** — compact model-call diagnostics: elapsed time,
  parse status, editor verdict/score, retry count, and errors. It deliberately
  does not store prompts or draft prose.

Runtime state, logs, locks, snapshots, and local credentials must not be
committed. Keep the existing ignore rules for `data/` and other local state.

## Automation boundaries

Keep deterministic execution in Python: scheduling, stage transitions,
locking, API calls, timeouts, retry limits, recovery, verification, and
publishing integrations. Keep durable state in SQLite. Use filesystem artifacts
for inspectable handoffs between stages.

The ICM-inspired contract layer lives in `stages/` and `_shared/`: each stage declares inputs, process, outputs, and failure semantics; stable cross-stage rules have one canonical home. This is documentation/context organization, not an execution runtime. There is no ICM runtime dependency or second orchestrator: Python owns execution, routing, retries, and recovery; SQLite owns durable state; filesystem artifacts provide inspectable handoffs.

The Writer receives a structured evidence brief. Source excerpts are included only when present in the research artifact; missing evidence is marked rather than fabricated. Editor output is validated against the single seven-axis, 12/14 contract. Transient API failures, malformed JSON, and revision failures are retried and preserved under `content/pending-review/`; matching later cycles resume those drafts. They are not mislabeled as editorial rejections. See [`stages/README.md`](stages/README.md).

## Delivery

- Buttondown list: [first-friction](https://buttondown.com/first-friction)
- Publications are called **Dispatches**.
- Formats: **Signals** (free) and **Correlations** (paid).
- Buttondown release creates drafts; sending is a human action.

## Environment note

In Unsloth Studio sessions, `HOME` may point at the project directory and hide
the keyring `gh` login. If using the local CLI in that environment, set
`HOME` to the account's normal home directory before running `git` or `gh`.
Do not hard-code a machine-specific home path in shared automation.

## Principles

- Public feeds only — no scraping behind social logins.
- Human review remains in the publishing path; nothing is sent as a newsletter
  without an explicit human send action.
- Editorial standards remain strict: the Editor judges the written Dispatch,
  not just the research verdict.
