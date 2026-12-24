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
| `collect.py` | Harvest public RSS/arXiv + allowlisted Gmail newsletters + Instapaper bookmarks + social-inbox leads; dedupe; theme-cluster -> `data/candidates.json` |
| `draft.py` | Pick strongest theme, fetch sources, write grounded draft to `content/drafts/` |
| `verify_draft.py` | Grounding gate: fail any paragraph without a citation (URL or gws id) |
| `render_site.py` | Render reviewed drafts to `dispatches/*.html` using `design/brand.css` |
| `serve.py` | Static server with security headers (HSTS, CSP, frame-block) on :3080 |
| `publish.py` | Push an approved dispatch to Buttondown as a draft (key from keychain; re-runs the gate first) |
| `cycle.sh` | Orchestrator: collect -> draft -> verify -> publish to SITE. The 2h unit. |

### Delivery

- Site: static files at repo root (`index.html`, `archive.html`, `dispatches/`,
  `design/brand.css`). Served by `serve.py` through the gitrealm Cloudflare tunnel.
- Subscriptions: Buttondown embed form (`first-friction` list).
- Sending: `publish.py` creates Buttondown drafts from approved dispatches.
  Buttondown newsletter id `news_4vj9mmdgab89tan8ewgn1cb36x`, slug `first-friction`.
  API key stored in macOS keychain (`firstfriction-api-key`), never in the repo.
  `publish.py` re-runs the grounding gate and refuses uncited drafts; it creates
  a draft by default, sends only with `--send`.

### Scheduling (launchd, this machine)

| Job | plist | Cadence |
|---|---|---|
| `com.firstfriction.collect` | `~/Library/LaunchAgents/com.firstfriction.collect.plist` | every 2h, runs `cycle.sh` |
| `com.firstfriction.serve` | `~/Library/LaunchAgents/com.firstfriction.serve.plist` | KeepAlive, runs `serve.py` |

### Content flow — two channels, two rules

Signal priority: **(1)** RSS feeds + allowlisted newsletters, **(2)** X/LinkedIn
social-inbox leads, **(3)** Instapaper (static reading list — delta-only via
data/instapaper-snapshot.json; only bookmarks newer than the last processed id
are harvested).

```
data/candidates.json -> content/drafts/ -> [verify gate]
   pass -> content/published/ -> dispatches/*.html  (SITE: automatic, every 2h)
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
mechanically; failing drafts are quarantined, never reviewed or published.

## Workflow

1. Collect: `cycle.sh` (or `python3 pipeline/collect.py`)
2. Draft + gate: `draft.py` then `verify_draft.py`
3. Site: passing drafts land in `content/published/` and render automatically
4. Newsletter: Deniz picks from `content/published/` and sends via Buttondown

## Environment

In Unsloth Studio sessions `HOME` points at the project dir and hides the keyring
gh login. Prefix git/gh commands with `HOME=/Users/bluebirddoodle`.
Details: `local-docs/notes-gh-home-quirk.md`.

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
