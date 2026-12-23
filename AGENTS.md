# first-friction — working agreement

Working style follows the pi coding agent conventions (concise, direct, no fluff).

## Grounding rule (hard gate)

Every published claim must trace to a fetched source URL recorded in the draft.
No URL, no claim. Drafts without citations are rejected before review.

## Workflow

1. Collect: `python3 pipeline/collect.py` (public feeds only, no social logins)
2. Ground: drafts in `content/drafts/` cite items from `data/candidates.json`
3. Review: user approves; nothing publishes without sign-off
4. Publish: site + newsletter provider

## Environment

In Unsloth Studio sessions `HOME` points at the project dir and hides the keyring
gh login. Prefix git/gh commands with `HOME=/Users/bluebirddoodle`. Details:
`local-docs/notes-gh-home-quirk.md`.

## Git

- Commit only files changed in this session; stage explicit paths, never `git add -A`.
- Message format: `{feat,fix,docs}: <concise message>`.
- Never commit unless the user asks.

## Skills

Canonical copies live in `skills/<name>/SKILL.md` (skill-creator anatomy:
frontmatter name+description, short body, detail in references).
Symlinked into `~/.codex/skills/` for agent discovery. Keep them consistent:
edit in the repo, not via the symlink target elsewhere.

## User override

If user instructions conflict with a rule here, ask for explicit confirmation
before overriding. Only then execute.
