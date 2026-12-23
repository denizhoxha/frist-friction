---
name: newsletter-grounding
description: Hard gate for every first-friction draft. Use when writing, reviewing, or publishing any newsletter issue, article, or site copy. Enforces that every published claim cites a fetched source URL, and that vendored agent skills are pinned to a commit.
---

# Newsletter grounding (zero fake news)

The product is trust. A draft that cannot show its receipts never publishes.

## Rules

1. **No URL, no claim.** Every factual sentence in a draft must cite a source that was actually fetched this session or present in `data/candidates.json`. Fetch before writing, never after.
2. **Cite what the source says.** A claim may not go beyond the fetched text (no extrapolating, no "this means that" presented as fact). Interpretation is allowed only when labeled as the newsletter's take.
3. **Draft format.** Each claim paragraph carries inline source links; the draft ends with a Sources list (title + URL + fetch date).
4. **Mechanical check.** Run `python3 pipeline/verify_draft.py <draft>` before asking for review. It fails any paragraph without a citation. Failing drafts never reach `content/review/`.
5. **Email sources.** Inbox material may only be used from allowlisted public-newsletter senders (`pipeline/collect.py` EMAIL_ALLOWLIST). Nothing private is ever quoted or paraphrased in published copy.
6. **Skill supply chain.** Skills vendored into `skills/` or symlinked to `~/.codex/skills/` must be pinned to an upstream commit hash recorded in `skills/PINNED.md`. Never install "latest" from a registry or leaderboard (see the skills.sh poisoning incident, Dec 2026).
7. **Publish gate.** Nothing goes live without Deniz's explicit sign-off on the verified draft.

## Verification workflow

```
pipeline/collect.py          # harvest, dedupe, theme-tag -> data/candidates.json
fetch sources               # save raw text -> data/fetched-sources.json
write draft                 # content/drafts/NNN-slug.md, inline citations
pipeline/verify_draft.py    # mechanical gate
 Deniz review               # content/review/ after gate passes
```
