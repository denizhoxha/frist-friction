# first-friction — AI signals newsletter

A curated AI newsletter built on **correlation**, not just aggregation:
pulling public signals from blogs, papers, and news, then connecting them
into themes readers can't get from any single source.

## Structure

```
pipeline/collect.py     # pulls public RSS/arXiv feeds, dedupes, clusters by theme
data/candidates.json    # latest collected items (machine-generated, pre-review)
data/seen.json          # dedupe memory
content/drafts/          # newsletter drafts awaiting your review
site/                   # the public site (landing + archive + subscribe)
```

## Workflow

1. **Collect** — `python3 pipeline/collect.py` (or let launchd run it on a schedule)
2. **Curate** — I read `data/candidates.json`, find cross-source correlations,
   draft the newsletter into `content/drafts/`
3. **You review** — edit/approve; nothing publishes without your sign-off
4. **Publish** — push to the site + send via your newsletter provider
   (Buttondown/Kit recommended for subscription + payments)

## Delivery

- Buttondown list: `first-friction` (buttondown.com/first-friction)
- Subscribe form on the site posts to `buttondown.com/api/emails/embed-subscribe/first-friction`
- Publications are called **Dispatches**; formats: Signals (free), Correlations (paid)

## Environment quirk (IMPORTANT)

In Unsloth Studio sessions, `HOME` points at the project directory, which hides the keyring `gh` login. **Always prefix git/gh commands with `HOME=/Users/bluebirddoodle`** (or export it) before pushing. See `local-docs/notes-gh-home-quirk.md`.

## Principles

- Public feeds only — no scraping behind social logins (ToS safety)
- Human in the loop for anything published
- Cadence: frequent short signal updates + one deep weekly digest (paid)
