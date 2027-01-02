# first-friction — working agreement & product index

This file is the single source of truth. It indexes the product principles and
the running system. Read it first; it tells you what exists, what each piece
does, and the rules that govern changes.

Working style follows pi coding-agent conventions: concise, direct, no fluff.

---

## Product principles (the moat — never compromise these)

1. **Grounding is the product.** Every published claim traces to a source we
   fetched. No URL, no claim. Opinions are blockquoted and labeled. A draft
   that cannot show its receipts never publishes.
2. **Correlation over aggregation.** We do not resurface news; we connect
   disconnected signals into a thesis. That editorial layer is the value.
3. **Human sign-off before publish.** Automation collects, drafts, and gates.
   A human approves. Nothing goes live without Deniz.
4. **Public sources only.** No social logins, no scraping behind auth.
   Email source is allowlisted public newsletters only (never private mail).
   Social signals (X, LinkedIn) enter via `social-inbox/*-leads.txt` — Deniz
   pastes public post links; the pipeline never logs into X/LinkedIn.
5. **Boring, durable plumbing.** Prefer the simplest thing that runs unattended
   on this always-on machine. One language (Python), thin shell wrappers,
   launchd for scheduling. No framework sprawl.

---

## System index (what exists and what it does)

### Pipeline (`pipeline/`) — one language: Python

| File | Role |
|---|---|
| `db.py` | **SQLite state (`data/pipeline.db`) — the source of truth**: `signals` (every harvested item + pool membership), `stories` (the ledger), `runs` (one row per cycle), `judge_rounds` (every editor pass/reject). JSON files are derived exports | 
| `collect.py` | Harvest all channels (RSS/arXiv + allowlisted Gmail newsletters + Instapaper + social-inbox), build the rolling **today-pool**: 26h window, source-tiered (primary feeds / curated / arXiv) with per-tier caps so no firehose floods the pool -> signals table + `data/candidates.json` export |
| `research.py` | The story gate, orchestrated through the Unsloth API: **scout** (dedup pool vs ledger) -> **deep research** (cherry-pick 6-10, validate vs primary sources, correlate; `--tier paid` swaps in the Correlations brief: macro cross-domain connections, pool as seeds only) -> **correlator** (NEW/CONTINUE/NONE) -> `data/research-latest.json` + runs table |
| `unsloth_client.py` | Thin client for the local Unsloth Studio API (:8888): threads bound to the First Friction project, chat completions + research-run lifecycle. Key from keychain (`firstfriction-unsloth-key`). Persona briefs are LOCAL md files (`agents/_personas/*.md`) — the Unsloth-hosted persona copies were removed 2026-12-31 |
| `ledger_update.py` | Record freshly drafted stories in `data/story-ledger.json` — the dedup memory scout/correlator read |
| `draft.py` | Writer path: `--tier free` -> `first-friction-writer`, `--tier paid` -> `first-friction-correlations-writer`; `--verdict path` picks the verdict JSON. Editor judge is tier-aware. Quiet no-op when verdict is none. No themes, no templates, no mechanical fallback |
| `verify_draft.py` | Grounding gate: fail any paragraph without a citation (URL or gws id) |
| `publish_ghost.py` | Mirror gate-passed dispatches to the Ghost site (firstfriction.com) via the Admin API — the publishing channel |
| `publish.py` | Push an approved dispatch to Buttondown as a draft (key from keychain; re-runs the gate first) |
| `cycle.sh` | Orchestrator: collect -> research -> draft -> ledger -> verify -> release. The 2h unit. |

### Personas (LOCAL md files in `agents/_personas/` — the source of truth;
the Unsloth-hosted copies were removed 2026-12-31. Performance reviews live
in `agents/PERSONA-NOTES.md`)

| Persona | Role |
|---|---|
| `first-friction-scout` | Dedup today's pool against the ledger; NEW / UPDATE / EXTENSION / SKIP |
| `first-friction-correlator` | NEW / CONTINUE / NONE; a CONTINUE names the prior dispatch + delta |
| `first-friction-writer` | Writes the FREE dispatch prose (daily signals story): numbered citations `[n]` matching a numbered Sources list, one source per claim, no meta-commentary, no filler, no trust-me disclaimers; markdown only |
| `first-friction-correlations-writer` | Writes the PAID dispatch prose (DAILY Correlations): macro dot-connecting across the AI space — technology, economics, geopolitics, compute supply chains (war -> chips -> compute prices -> open-weight models -> geopolitics). A popular news story is GOOD material as the entry point — never as a recap; the value is the connection the reader did not see. Quiet weeks connect the background instead. Same citation/style rules; never re-announces |
| `first-friction-editor` | Publish judge over the **written** text: news/correlation/value/freshness/prose/claims/clarity (7 axes, 0-2 each); publish at 12/14+; returns concrete `fixes[]` on reject. API errors, malformed JSON, and invalid score contracts are execution errors—not editorial rejections. `tier=paid` tells it to score 'value' as worth-paying-for |

Deep research itself runs as a research-run (not a persona chat) on the
external Splash model the UI uses — never a local GGUF load. One thread hosts
at most one research run ever, so each cycle gets a dated thread id
(`ff-research-YYYYMMDD-HHMM`), bound to the **First Friction** project
(`7564431b-bcb2-47db-9259-30b334905406`) whose instructions document the
pipeline contract.

### Delivery

- Site: **Ghost** at `firstfriction.com` (Docker container `ghost`, defined in
  `ghost/docker-compose.yml`, content in `ghost/content/`). Dispatches are mirrored
  there by `publish_ghost.py` each cycle. The handcrafted static site is sunset.
- Subscriptions: Buttondown embed form (`first-friction` list).
- Sending: `publish.py` creates Buttondown drafts from approved dispatches.
  Buttondown newsletter id `news_4vj9mmdgab89tan8ewgn1cb36x`, slug `first-friction`.
  API key stored in macOS keychain (`firstfriction-api-key`), never in the repo.
  `publish.py` re-runs the grounding gate and refuses uncited drafts; it creates
  a draft by default, sends only with `--send`.

### Scheduling (launchd, this machine)

| Job | where | Cadence |
|---|---|---|
| free signals cycle | **Unsloth scheduled task** (Studio UI — the API refuses key-based writes: "can only be changed from the Unsloth app") | every 2h, prompt runs `cycle.sh free` |
| paid Correlations piece | **Unsloth scheduled task** (Studio UI) | daily 06:00 Europe/Vienna, prompt runs `cycle.sh paid` |
| Ghost site | `ghost/docker-compose.yml` (Docker, `restart: unless-stopped`) | serves firstfriction.com on :3080 |

Scheduled-task constraints learned the hard way: `maxRunMinutes` must be 180
(deep research runs 10-30+ min; the 30 default kills it), `tools: ["code"]`,
`access: full`, bound to the First Friction project. The old launchd
`com.firstfriction.collect` job is UNLOADED — two schedulers firing the same
cycle would double-run research and risk duplicate dispatches.

### Content flow — two channels, two rules

Signal priority: **(1)** RSS feeds + allowlisted newsletters, **(2)** X/LinkedIn
social-inbox leads, **(3)** Instapaper (static reading list — delta-only via
data/instapaper-snapshot.json; only bookmarks newer than the last processed id
are harvested).

```
data/candidates.json -> content/drafts/ -> [verify gate]
   pass -> content/published/ -> Ghost (firstfriction.com)  (automatic, every 2h)
   fail -> content/quarantine/
```

- **Site** publishes automatically each cycle; the grounding gate is the only
  barrier. No per-dispatch approval for the site.
- **Newsletters** are a separate channel: Buttondown drafts via `publish.py`
  (default, no send); sending is always Deniz's manual action.

---

## Grounding rule (hard gate)

Every published claim must trace to a fetched source URL (or an allowlisted
gws message-id) recorded in the draft. `verify_draft.py` enforces it
mechanically with named rules (cite / judgment / dead-cite / orphan-src /
source-list / duplicate), each printing the line, the excerpt, and a concrete
FIX instruction so the writer LLM knows exactly what to repair. Failing
drafts are quarantined, never reviewed or published.

**Source selection — the lab-owned rule.** When a signal is about a lab's own
model, product, release, research or conduct, the lab's own page (openai.com,
anthropic.com, blog.google, …) IS the primary source and is sufficient by
itself — self-authenticating, no press corroboration required. Research must
find the vendor page before citing press coverage of the same event, and must
not discard a signal for lack of secondary coverage when the vendor
announcement exists. Third-party claims about the lab (allegations, market
impact) still need their own sources.

**Judgment labeling.** Interpretation is allowed only when labeled: a
blockquote beginning `> Judgment:` (or `Judgment, not sourced fact:`). Plain
uncited interpretation prose fails the gate — the Dec-25 quarantine of a
15/16 editor-passed draft happened exactly this way.

For newsletter items (`gws:message-id:*`), the research run reads the actual
email body via the gws CLI (same allowlisted-public-mail path as collect.py —
never private mail). If a body can't be read, the run marks the claim as a
lead, not a fact.

## Writing style (the writer persona owns this)

`first-friction-writer` writes every dispatch; `first-friction-editor` judges
the written text. The style rules live in the writer's persona instructions
(numbered citations, no `[source]` spam, no LLM-reasoning voice, no filler,
no "read the receipts and decide" disclaimers, inferences labeled as
judgment). `publish_ghost.py` turns `[n]` markers into superscript anchors into
the numbered Sources list when it mirrors a dispatch to Ghost.

## Publishing strategy (the story gate)

The 2h cycle does NOT publish "whatever arrived in the last 2 hours".

1. **Today-pool**: `collect.py` keeps a rolling 26h window of signals from all
   channels, tiered by source value (primary feeds > curated newsletters/social
   > arXiv) with per-tier caps, so the firehose can't flood the pool.
2. **Cherry-pick**: deep research selects the 6-10 signals that carry value and
   explicitly discards the routine ones with reasons.
3. **Writer -> Editor loop**: the writer persona drafts the prose from the
   verdict; the editor judge scores the WRITTEN text on seven axes (0-2 each) and
   publishes only at 12/14+. A reject flips the verdict to none for that
   cycle and logs the fixes — the editor's reject is final, not argued in chat.
4. **Ledger**: published stories land in `data/story-ledger.json`; a story only
   re-ships as a CONTINUE when there is a real delta (UPDATE/EXTENSION).
5. **No story -> no dispatch.** A quiet cycle is a valid, expected outcome.
6. **Tiers.** `tier: free` dispatches are *interesting things happening* —
   daily signals stories (`first-friction-writer`), every 2h. `tier: paid`
   dispatches are *connecting the dots* — the Correlations piece
   (`first-friction-correlations-writer`), ONE per day: macro connections
   across the AI space (war -> chips -> compute prices -> open-weight models
   -> geopolitics), not follow-ups to recent articles. Same pipeline, two
   entry points: `cycle.sh free` / `cycle.sh paid`; the editor scores 'value'
   as worth-paying-for on paid.
7. **Reader perspective (both tiers).** The average reader is a busy
   practitioner without deep specialist knowledge of the subfield a story
   touches: every term glossed on first use, the 'why it matters' stated,
   and the editor's `clarity` axis (one of seven, 0-2) enforces it — publish at 12/14.

## Workflow

1. Collect: `cycle.sh` (or `python3 pipeline/collect.py`)
2. Research gate: `research.py` (scout -> deep research -> correlator -> judge)
3. Draft + gate: `draft.py` then `verify_draft.py` (only when verdict = story)
4. Site: passing drafts land in `content/published/` and render automatically
5. Newsletter: Deniz picks from `content/published/` and sends via Buttondown

## Environment

In Unsloth Studio sessions `HOME` points at the project dir and hides the keyring
gh login. Prefix git/gh commands with `HOME=/Users/bluebirddoodle`.
Details: `local-docs/notes-gh-home-quirk.md`.

### Keychain conventions (secrets never live in the repo)

| Service name | What | Used by |
|---|---|---|
| `firstfriction-api-key` | Buttondown API key | `publish.py` |
| `firstfriction-unsloth-key` | Unsloth Studio API key (`sk-unsloth-…`, full access) | `research.py` — deep research via `http://localhost:8888` |

Read with `HOME=/Users/bluebirddoodle security find-generic-password -s <service> -w`
(the HOME quirk applies to `security` too). Create/rotate only by Deniz.

### Unsloth deep research (pipeline/research.py)

- Backend: Unsloth Studio at `http://localhost:8888` (the Splash `:8000`
  endpoint has NO web search — research must go through Studio).
- Flow: create thread → add user message → `POST /api/chat/research-runs`
  → poll until `awaiting_approval` → `POST …/approve` with
  `{planRevision, planHash}` → poll until `completed`.
- Gotchas (verified 2026-12-25): `budgets` keys are camelCase (`maxSteps`,
  not `max_steps`); default `maxSteps: 12` is too low for a full sweep —
  use 25; one run per thread (create a fresh thread per cycle); findings
  land in the thread's assistant message as `source` blocks (url/title/
  description), the run's `report` field can be truncated.
- No hardcoded themes: the question is built from `data/candidates.json`
  and the run decides whether a story exists. No story → no draft that
  cycle (nothing is forced).

## Git

- Commit only files changed in this session; stage explicit paths, never `git add -A`.
- Message format: `{feat,fix,docs}: <concise message>`.
- Never commit unless the user asks.
- `data/`, logs, and `content/quarantine/` are gitignored — never commit runtime data.

## Skills

Canonical copies live in `skills/<name>/SKILL.md` (skill-creator anatomy).
Symlinked into `~/.codex/skills/` for agent discovery. Edit in the repo, not
via the symlink target elsewhere.

## Open work

- Payments via Lemon Squeezy — issue #6
- Approve first dispatches — issue #5
- (done) email delivery wired via Buttondown API — see Delivery above

## User override

If user instructions conflict with a rule here, ask for explicit confirmation
before overriding. Only then execute.


## ICM-inspired stage contracts

`stages/` documents each production stage's inputs, process, outputs, and checks. `_shared/` holds stable cross-stage contracts. These files organize agent context and artifacts; they do not execute work or own state. `pipeline/run_cycle.py` remains the single orchestrator and SQLite remains authoritative. See [`stages/README.md`](stages/README.md).
