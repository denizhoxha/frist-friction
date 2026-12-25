#!/usr/bin/env python3
"""research.py — the story gate. No hardcoded themes, ever.

Pipeline stages (personas live in Unsloth, fetched at runtime — never
hardcoded here):

  1. SCOUT      reads today's signal pool + the story ledger
                (data/story-ledger.json) and labels each signal
                NEW / UPDATE / EXTENSION / SKIP. Only NEW/UPDATE/EXTENSION
                survive; a story is re-covered only when it has a real delta.
  2. RESEARCH   deep research (Unsloth, external Splash model) cherry-picks
                the 6-10 highest-value signals from the pool, validates them
                against primary sources, and correlates. It decides whether
                a story exists — "none" is a valid answer.
  3. CORRELATOR turns validated research into a dispatch decision:
                NEW / CONTINUE (names the prior dispatch + the delta) / NONE.

Publishing cadence: the cycle runs every 2h, but a dispatch publishes at most
once per story per day (ledger-gated) — the pool is "today", the picks are
cherry-picked, and repeats only ship with a real delta.

Outputs data/research-latest.json:
  {"verdict": "story"|"none", "kind": "new"|"continue"|null,
   "continues": <dispatch number|null>, "title": str, "thesis": str,
   "delta": str|null, "findings": [...], "sources": [...], "run_id": str}

Exit codes: 0 = research completed (verdict inside the JSON),
1 = infrastructure failure (no key, API down, timeout).
"""
import json, re, sys, time, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import unsloth_client as uc
import db

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
LEDGER = DATA / "story-ledger.json"
OUT = DATA / "research-latest.json"
THREAD_ID_PREFIX = "ff-research-"   # one thread per cycle; a thread hosts
                                    # at most ONE research run ever (409 after),
                                    # so each cycle gets a dated thread id
RUN_TIMEOUT_S = 3600
POLL_S = 20

CORRELATIONS_INSTRUCTIONS = """You are the research engine for first-friction's
PAID Correlations piece. Your brief is different from the daily signals run:

Look for CONNECTIONS across the AI space as a whole — technology, economics,
geopolitics, security, compute supply chains. The canonical shape: a war
affects chip supply, chip supply affects compute prices, compute prices
affect who can train or run open-weight models, which affects the geopolitics
of AI adoption. One argument, built across domains that never mention each
other.

When a big news story is gaining popularity, it is GOOD material for a
Correlations piece — but never as a recap. Use the popular story as the
entry point and connect it to the forces around it: what it changes, what it
costs, who it advantages, what it reveals about the layer underneath. The
reader already knows the headline; the value is the connection they did not
see. A quiet week with no popular story is also fine — then connect dots
across the background instead.

You are given the current signal pool as SEEDS only. Your job:
1. Take the seeds that hint at a cross-domain connection — or ignore them all.
2. Research WIDER: follow the supply chains, pricing, policy and security
   threads the seeds imply, using primary sources (vendor pages, government
   data, original reporting, academic work). Newsletters/social are leads.
3. Decide whether the threads connect into ONE evidenced thesis. Causal links
   must be sourced; if A->B is your inference, say so explicitly.
4. If nothing connects honestly, verdict none. Do not manufacture a story.

Rules:
- Only claim what a source you actually fetched supports. Every fact gets a URL.
- Prefer 6-10 sources examined hard over 30 skimmed.
Return JSON: {"picked": [str, ...], "discarded": [{"signal": str, "why": str}],
"verdict": "story"|"none", "title": str, "thesis": str,
"reason_if_none": str|null, "findings": [{"claim": str, "url": str}],
"connects": [str, ...]}"""

RESEARCH_INSTRUCTIONS = """You are the research engine for first-friction, a
grounded AI-signals newsletter. You are given today's signal pool (vendor
announcements, curated newsletter/social leads, and a capped slice of arXiv).

Your job has two parts:

1. CHERRY-PICK. From the whole pool, select the 6-10 signals that actually
   carry value for a dispatch: primary-source announcements, significant
   releases, or papers that change what is possible. Discard routine items
   (incremental arXiv entries, listicles, product marketing without news).
   Say explicitly which pool items you discarded and why.

2. VALIDATE + CORRELATE. For the cherry-picked signals, verify against
   primary sources (vendor pages, original reporting — newsletters and social
   posts are leads, never receipts) and decide whether they connect into a
   real thesis. Correlation over aggregation: connect disconnected signals
   into ONE story, or honestly conclude there is none.

Rules:
- Only claim what a source you actually fetched supports. Every fact gets a URL.
- Decide honestly: if the picked signals do not connect, verdict none with a
  one-line reason. Do not manufacture a story.
Return JSON: {"picked": [str, ...], "discarded": [{"signal": str, "why": str}],
"verdict": "story"|"none", "title": str, "thesis": str,
"reason_if_none": str|null, "findings": [{"claim": str, "url": str}],
"connects": [str, ...]}"""


def log(msg):
    print(f"[research] {msg}", flush=True)


def load_json(path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


def ledger_summary(ledger):
    """Compact history for the scout/correlator: what stories ran, when."""
    stories = ledger.get("stories", [])
    if not stories:
        return "(no dispatches yet — this would be the first story)"
    lines = []
    for s in stories[-8:]:
        lines.append(f"- dispatch {s.get('dispatch')}: {s.get('title')} "
                     f"[{s.get('kind', 'new')}] ({s.get('date')})")
    return "\n".join(lines)


def signals_block(cands, limit=60):
    """The today-pool as a scout-ready list. The pool is already tiered and
    capped by collect.py, so this is simply the working set for the cycle."""
    lines = []
    for it in cands.get("items", [])[:limit]:
        src = it.get("source", "?")
        lines.append(f"- {it.get('title', '?')} [{src}]")
    return "\n".join(lines)


def extract_json(text):
    """Pull the first JSON object out of a model reply (may be fenced).

    Tolerates truncation: if the object never closes, salvage the complete
    top-level key/value pairs that did arrive."""
    text = re.sub(r"```(?:json)?\s*", "", text).strip()
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except Exception:
                    return None
    # truncated: salvage complete "key": value pairs
    body = text[start:]
    salvaged = {}
    for m in re.finditer(r'"(\w+)":\s*("(?:[^"\\]|\\.)*"|\[[^\]]*\]|\{[^{}]*\}|null|true|false|-?\d+(?:\.\d+)?)', body):
        key, raw_val = m.group(1), m.group(2)
        try:
            salvaged[key] = json.loads(raw_val)
        except Exception:
            continue
    # arrays of one-object-per-line (findings lists) survive truncation even
    # when the bracket regex above fails: parse each complete line object
    if "findings" in body and not salvaged.get("findings"):
        fstart = body.find('"findings"')
        objs = []
        for line in body[fstart:].split("\n"):
            line = line.strip().rstrip(",")
            if line.startswith('{"claim"'):
                try:
                    objs.append(json.loads(line))
                except Exception:
                    pass
        if objs:
            salvaged["findings"] = objs
    return salvaged if salvaged else None


def stage_scout(cands, ledger):
    """Stage 1: label today's pool NEW/UPDATE/EXTENSION/SKIP against the ledger.

    The pool is the rolling today-window (collect.py tiers + caps it), so the
    scout sees the whole day's worth of signal, not just the last 2h batch."""
    scout = uc.persona_description(uc.PERSONA_SCOUT)
    user = (f"Past dispatches (story ledger):\n{ledger_summary(ledger)}\n\n"
            f"Today's signal pool:\n{signals_block(cands)}\n\n"
            "Label each signal. Output JSON: "
            '{"labels": [{"signal": str, "verdict": "NEW"|"UPDATE"|'
            '"EXTENSION"|"SKIP", "delta": str|null, "relates_to": int|null}]}')
    reply = uc.chat(scout, user)
    data = extract_json(reply)
    if not data or "labels" not in data:
        log(f"scout reply unparseable; treating all signals as NEW:\n{reply[:300]}")
        return [s.get("title", "?") for s in cands.get("items", [])], []
    keep, dropped = [], []
    for lab in data["labels"]:
        v = (lab.get("verdict") or "SKIP").upper()
        if v in ("NEW", "UPDATE", "EXTENSION"):
            keep.append(lab.get("signal", ""))
        else:
            dropped.append(lab.get("signal", ""))
    log(f"scout: {len(keep)} actionable, {len(dropped)} skipped as unchanged")
    return keep, dropped


def stage_research(signals, cands, tier="free"):
    """Stage 2: deep research cherry-picks 6-10 from the pool, validates and
    correlates. Paid tier gets the Correlations brief (macro connections,
    seeds-only pool). Returns run dict."""
    kept_titles = set(signals)
    kept = [it for it in cands.get("items", [])
            if it.get("title") in kept_titles] or cands.get("items", [])
    lines = [f"- {it.get('title')} [{it.get('source')}]" for it in kept[:60]]
    if tier == "paid":
        question = ("These are today's seeds (deduped, tier-capped). They are "
                    "NOT the story — they are starting points for cross-domain "
                    "connections. Research wider per your instructions and "
                    "decide whether distant forces connect into one evidenced "
                    "thesis. Follow the JSON format in your instructions.\n\n"
                    + "\n".join(lines))
        instructions = CORRELATIONS_INSTRUCTIONS
    else:
        question = ("Here is today's signal pool (already deduped and tier-capped). "
                    "Cherry-pick the 6-10 that carry value, discard the routine, "
                    "then validate your picks against primary sources and decide "
                    "whether they connect into a real story. Follow the JSON "
                    "format in your instructions.\n\n" + "\n".join(lines))
        instructions = RESEARCH_INSTRUCTIONS

    thread_id = f"{THREAD_ID_PREFIX}{time.strftime('%Y%m%d-%H%M', time.gmtime())}"
    uc.ensure_thread(thread_id, "first-friction research")
    mid = uc.add_message(thread_id, "user", question)
    st, run = uc.research_run(question, instructions, thread_id, mid,
                              budgets={"maxSteps": 14, "maxSources": 30})
    if st != 202 or not isinstance(run, dict):
        raise uc.UnslothError(f"research run creation failed {st}: {run}")
    run_id = run["id"]
    log(f"deep research started: {run_id}")

    deadline = time.time() + RUN_TIMEOUT_S
    approved = False
    while time.time() < deadline:
        st, d = uc.research_status(run_id)
        if st != 200 or not isinstance(d, dict):
            log(f"status poll failed {st}; retrying")
            time.sleep(POLL_S)
            continue
        status = d.get("status")
        if status == "awaiting_approval" and not approved:
            st2, _ = uc.research_approve(run_id, d.get("planRevision", 1),
                                         d.get("planHash", ""))
            approved = st2 == 200
            log(f"plan approved: {approved}")
        elif status in ("complete", "completed"):
            return d
        elif status in ("failed", "error", "cancelled"):
            raise uc.UnslothError(
                f"research run {status}: {(d.get('error') or '')[:200]}")
        time.sleep(POLL_S)
    uc.research_cancel(run_id)
    raise uc.UnslothError("research timed out; cancelled")


def stage_correlator(research, ledger):
    """Stage 3: NEW / CONTINUE / NONE against the ledger.

    The deep-research report may itself be truncated (model output limit), but
    it usually embeds a complete JSON verdict — prefer that when present, and
    only ask the correlator persona for the NEW/CONTINUE/NONE decision."""
    report = research.get("report") or ""
    if isinstance(report, list):
        report = "\n".join(str(x) for x in report)
    report = str(report)

    # 1. if the report embeds a parseable verdict JSON, use it directly
    embedded = extract_json(re.sub(r"```(?:json)?\s*", "", report))
    if embedded and embedded.get("verdict") in ("story", "none"):
        log("correlator: using verdict embedded in research report")
        return embedded

    # 2. otherwise ask the correlator persona
    corr = uc.persona_description(uc.PERSONA_CORRELATOR)
    sources = research.get("sources") or []
    src_lines = "\n".join(f"- {s.get('url', s) if isinstance(s, dict) else s}"
                          for s in sources[:15])
    user = (f"Past dispatches (story ledger):\n{ledger_summary(ledger)}\n\n"
            f"Deep research output:\n{report[:14000]}\n\n"
            f"Sources the research actually fetched:\n{src_lines}\n\n"
            "Decide: NEW, CONTINUE, or NONE. Output ONLY the JSON described "
            "in your instructions — no prose before or after it.")
    reply = uc.chat(corr, user, max_tokens=8192)
    data = extract_json(reply)
    if not data:
        log(f"correlator reply unparseable:\n{reply[:300]}")
        return None
    return data


def stage_judge(markdown_text, out, ledger, max_tokens=4096, tier="free"):
    """Stage 4: the Editor judges the WRITTEN dispatch, not just the verdict.

    The writer persona produced the prose; the editor decides whether it is
    worth publishing as written. Scores the 8 axes (0-2 each); publishes only
    at 14/16+. tier="paid" tells the judge to score 'value' as
    worth-paying-for. Unparseable = reject (strict)."""
    judge = uc.persona_description(uc.PERSONA_EDITOR)
    tier_line = ""
    if tier == "paid":
        tier_line = ("\nTIER: paid (Correlations). Score the 'value' axis as "
                     "worth-paying-for: an original connection across distant "
                     "domains (technology, economics, geopolitics), not a "
                     "recap of recent news. Publish threshold unchanged "
                     "(14/16).\n")
    user = (f"Proposed dispatch (written draft, markdown):\n\n{markdown_text[:16000]}\n\n"
            f"Past dispatches (story ledger):\n{ledger_summary(ledger)}\n"
            f"{tier_line}\n"
            "Judge this dispatch AS WRITTEN. Output only the JSON described "
            "in your instructions.")
    reply = uc.chat(judge, user, max_tokens=max_tokens)
    data = extract_json(reply)
    if not data:
        log(f"judge reply unparseable; rejecting:\n{reply[:300]}")
        return None
    return data


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", choices=("free", "paid"), default="free")
    args = ap.parse_args()

    # SQLite is the truth; candidates.json is a derived export of it
    con = db.connect()
    run_id = db.start_run(con, trigger="cycle", tier=args.tier)
    cands = load_json(DATA / "candidates.json", {"items": []})
    if not cands.get("items"):
        log("no signals collected; nothing to research")
        db.finish_run(con, run_id, status="no-story", error="empty pool")
        return 0
    ledger = db.ledger(con)

    try:
        signals, dropped = stage_scout(cands, ledger)
        db.finish_run(con, run_id, scout_keep=len(signals))
        if not signals:
            log("scout: everything is unchanged; no story this cycle")
            OUT.write_text(json.dumps(
                {"verdict": "none", "reason": "all signals already covered",
                 "dropped": dropped}, indent=1))
            db.finish_run(con, run_id, status="no-story",
                          verdict="none", error="all signals already covered")
            return 0

        research = stage_research(signals, cands, tier=args.tier)
        # persist the raw run immediately — deleting the thread destroys it
        (DATA / "research-raw-latest.json").write_text(json.dumps(research, indent=1))

        verdict = stage_correlator(research, ledger)
        if not verdict:
            log("correlator produced no verdict; treating as none")
            verdict = {"verdict": "NONE", "reason": "correlator unparseable"}

        v = (verdict.get("verdict") or "NONE").upper()
        # verdict vocabulary: the embedded research JSON says "story"/"none";
        # the correlator persona says NEW/CONTINUE/NONE. Accept both.
        is_story = v in ("NEW", "CONTINUE", "STORY")
        kind_raw = (verdict.get("kind") or "").lower()
        if is_story:
            kind = "continue" if (v == "CONTINUE" or kind_raw == "continue"
                                  or verdict.get("continues")) else "new"
        else:
            kind = None
        out = {
            "verdict": "story" if is_story else "none",
            "kind": kind,
            "continues": verdict.get("continues"),
            "title": verdict.get("title"),
            "thesis": verdict.get("thesis"),
            "delta": verdict.get("delta"),
            "reason_if_none": verdict.get("reason") or verdict.get("reason_if_none"),
            "picked": verdict.get("picked") or [],
            "discarded": verdict.get("discarded") or [],
            "findings": verdict.get("findings") or [],
            "sources": research.get("sources") or [],
            "run_id": research.get("id"),
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        OUT.write_text(json.dumps(out, indent=1))
        log(f"verdict: {out['verdict']} ({out['kind'] or '-'}) -> {OUT.name}")
        db.finish_run(con, run_id, status="ok" if out["verdict"] == "story" else "no-story",
                      research_id=out.get("run_id"), thread_id=None,
                      verdict=out["verdict"], title=out.get("title"),
                      collected=cands.get("harvested"), pool=cands.get("count"))
        # the writer (draft.py) then writes the prose and the Editor judge
        # checks the WRITTEN text (see draft.py)
        return 0
    except uc.UnslothError as e:
        log(f"FAILURE: {e}")
        db.finish_run(con, run_id, status="failed", error=str(e)[:500])
        return 1


if __name__ == "__main__":
    sys.exit(main())
