# Persona performance notes — the HR file

Like humans, personas get reviewed, coached, and (if nothing works) replaced.
This file is the review record: what each persona does well, where it fails,
what coaching was applied, and the evidence behind every judgment. Data lives
in pipeline.db (stories, rejected_stories, judge_rounds) and data/cycle.log —
re-run the analysis snippets below when reviewing.

Review cadence: after any week with >5 rejections, or after any persona change.

---

## first-friction-writer (free tier)

**Status: ON PROBATION — coached 2026-12-31, review after 10 cycles.**

Hired for: grounded dispatch writing, reader-perspective glossing, zero filler.

**Failure record (the reason for probation):** of ~17 recorded rejections,
the dominant cause (8) is *receipts outrunning claims* — load-bearing
sentences propped with index pages, secondary press, or sources that don't
say what the draft claims. Editor's recurring verdict: "the receipts are
not [there]". Examples from judge_rounds:
- "a Census Bureau bulletin for a BIS licence type" carrying the regulatory core
- "four of ten sources are index pages or a personal blog carrying the piece's
  most load-bearing claims"
- "the load-bearing backlash evidence is social posts laundered through TechCrunch"
- negative-existence claims ("Amazon has published no documentation for its
  Shopping MCP") that no citation can carry
- a $100M grant program sourced to a newsroom index URL

Also 4 rejections were *truncated drafts* — but post-mortem showed this was
the provider eating the token budget (Unsloth Splash ignores
enable_thinking:false), NOT the persona. Fixed in unsloth_client.py +
draft.py (budgets + retry-on-empty). Do not hold truncations against the
persona again; if they recur after the budget fix, it's a provider problem.

**Coaching applied 2026-12-31:** added the RECEIPT DISCIPLINE block to the
persona (primary-source-only for load-bearing claims; no negative-existence
claims without exhaustive verification; secondary sources must be named as
secondary; self-audit pass before finishing). Repo copy:
agents/_personas/first-friction-writer.md (kept in sync with the API).

**Review criteria (next review):** rejection rate on grounding causes should
drop from ~47% (8/17) to <20%. If it doesn't after 10 cycles: replace the
persona, not the writer prompt — the fault is in the persona's judgment, not
the contract.

---

## first-friction-correlations-writer (paid tier)

**Status: WATCH.** Same receipt-discipline failure mode expected (it shares
the writer DNA); not yet separately coached. If paid rejections cluster on
grounding, apply the same RECEIPT DISCIPLINE block to this persona.

---

## first-friction-correlator

**Status: COACHED — ledger dependency was the real fault.**

Failure record: labelled the METR/Anthropic story NEW three cycles running
(Dec 29-31), burning full draft + 3 judge rounds each time, because the
story-ledger.json it deduped against had gone stale (2 entries vs 51 db rows).
The persona wasn't broken — its input was. Ledger regenerated from db
2026-12-31; expect NEW-mislabels to collapse.

Also: "stapled unrelated stories" rejections (3 stories joined by a pun on
'gate') are a real correlator habit — watch for it in cycle logs.

**Review criteria:** if a re-run-without-delta rejection appears AFTER the
ledger fix, the persona is at fault and goes on probation.

---

## first-friction-scout

**Status: GOOD.** Dedup working: latest cycle "5 actionable, 21 skipped as
unchanged" — exactly the job. Known weakness: when its reply is unparseable
the pipeline treats ALL signals as NEW (logged 4x in cycle.log) — a
fail-open that inflates the pool. Consider fail-closed (skip cycle) if the
mislabel rate matters.

---

## first-friction-editor

**Status: STRONG — this is the persona that caught every other persona's
mistakes.** 58 rejects vs 21 publishes; every rejection reason on file is
specific, cited, and correct on audit. The 73% rejection rate is not a bug —
it's the grounding gate working. Do not tune the editor to publish more;
tune the writers until the editor has less to reject.

Known friction: the editor rejects at 8/10+ threshold, but several 13/14
drafts were rejected for receipt problems the mechanical gate can't see.
Candidate improvement: a pre-judge mechanical check in verify_draft.py that
flags index-page citations, so weak drafts die before burning 3 judge rounds.

---

## 2026-12-31 — structural change: DIGEST verdict + wider AI-news net

Diagnosis: the pipeline kept fixating on Anthropic because the 72h pool had
~4 real AI-industry signals/day (48% arXiv, 36% world wires) — one strong
signal + weak others = the correlator's only honest answers were "Anthropic
again" or "none". Two fixes shipped:

1. COLLECT: three Google News search feeds (AI / AI regulation / chips &
   export) registered as tier-1 sources (the machine-readable twin of the
   Google News notifications page, which is browser-only + mobile-app
   scoped); tier-1 window widened 72h -> 120h; Google News capped at 10
   items per query so a hot week can't flood tier 1.
2. CORRELATOR: third verdict DIGEST — 3+ genuine independent signals that
   don't correlate into one thesis ship as a multi-signal dispatch (one
   section per signal, one connective judgment) instead of forcing a thesis
   or returning none. Writer gets the shape contract; Editor judges the
   shape; Ghost tags dispatches `digest`. DIGEST is exempt from the
   per-title duplicate guard (its dedup is per-signal at the scout).

Review criterion: within 2 weeks, single-story re-runs should drop and
digest dispatches should appear when the pool is genuinely broad. If the
correlator starts shipping digests as a way to pad weak stories (judge
rejections clustering on "stapled" again), retract DIGEST.

## Review snippets (re-run these to refresh the evidence)

```bash
# rejection causes
sqlite3 data/pipeline.db "SELECT substr(reason,1,120), count(*) FROM rejected_stories GROUP BY 1 ORDER BY 2 DESC;"
# judge score distribution
grep "JUDGE REJECT" data/cycle.log | sed -E 's/.*REJECT round [0-9] \(([0-9?]+)\).*/\1/' | sort -n | uniq -c
# publish vs reject
sqlite3 data/pipeline.db "SELECT verdict, count(*) FROM stories GROUP BY verdict;"
# scout fail-open events
grep -c "scout reply unparseable" data/cycle.log
```

## Hiring/firing rule of thumb

1. First ask: is the persona's INPUT broken (stale ledger, truncated
   provider output, fail-open defaults)? Fix the input before judging the
   persona. (This cleared the correlator and half the writer's record.)
2. Then coach: one targeted rule block in the persona description, dated
   here, with a measurable review criterion.
3. Only then fire: two consecutive review cycles past the criterion with no
   improvement = replace the persona, keep the post-mortem in this file.
