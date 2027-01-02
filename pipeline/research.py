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
OUT = DATA / "research-latest.json"  # compatibility alias; main selects tier output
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

You are given the current signal pool as SEEDS only — and the seeds now
include WORLD-NEWS wires (BBC World, Al Jazeera, France24, DW World)
sitting beside the AI signals. Your job:
0. BEAT THE DAY FIRST. Before correlating anything, sweep today's world
   news like a reporter on assignment: what happened in the last 24-48h in
   war/geopolitics, trade and sanctions, chip supply and export controls,
   energy and compute infrastructure, money and markets. Read the wires in
   the seeds AND search for primary/original reporting on anything with
   cross-domain reach. A war, a sanctions package, an export-control rule,
   a submarine cable cut, an election — these are the raw material of a
   Correlations piece. Breadth first: scan wide, THEN go deep on the one
   thread that connects.
1. Take the seeds that hint at a cross-domain connection — or ignore them all.
2. Research WIDER: follow the supply chains, pricing, policy and security
   threads the seeds imply, using primary sources (vendor pages, government
   data, original reporting, academic work). Newsletters/social are leads.
   For world-news claims, cite the original reporting or the official
   document (government statement, filing, wire service) — never a
   newsletter's retelling.
   SOURCE SELECTION — the lab-owned rule (hard): when a signal is about a
   lab's own model, product, release or conduct, the lab's own page IS the
   primary source and is sufficient by itself — go find it before citing
   press coverage of the same event, and never discard a signal for lack of
   secondary coverage when the vendor announcement exists. Third-party
   claims about the lab (allegations, market impact) still need their own
   sources.
3. Decide whether the threads connect into ONE evidenced thesis. Causal links
   must be sourced; if A->B is your inference, say so explicitly.
4. If nothing connects honestly, verdict none. Do not manufacture a story.

Rules:
- Only claim what a source you actually fetched supports. Every fact gets a URL.
- Prefer 6-10 sources examined hard over 30 skimmed.
- OUTPUT ORDER IS A HARD REQUIREMENT: begin your reply with the JSON verdict
  object, THEN the prose analysis. The JSON is the machine-readable contract;
  prose that follows it is for humans. If you run out of room, the prose is
  what gets lost — never the verdict.
Return JSON FIRST, as the very first thing in your reply:
{"verdict": "story"|"none", "title": str, "thesis": str,
"reason_if_none": str|null, "findings": [{"claim": str, "url": str}],
"picked": [str, ...], "discarded": [{"signal": str, "why": str}],
"connects": [str, ...]}
After the JSON, write the full prose analysis (cherry-picks, validation,
corroboration, reasoning)."""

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
   sources — vendor pages and original reporting first; personal blogs,
   domain experts and influencers are legitimate sources when they carry real
   analysis — and decide whether they connect into a
   real thesis. Correlation over aggregation: connect disconnected signals
   into ONE story, or honestly conclude there is none.

SOURCE SELECTION — the lab-owned rule (hard):
- When a signal is ABOUT a lab's own model, product, release, research, or
  conduct, that lab's own page (openai.com, anthropic.com, blog.google,
  deepmind.google, openai.com/safety-alignment, help center, changelog) IS
  the primary source and is sufficient by itself. It is self-authenticating:
  the lab stating a fact about its own model needs no press corroboration.
- Never discard a signal, and never downgrade a finding to "secondary press
  only", when the lab's own announcement exists and is reachable — go find
  it (vendor news RSS, the vendor domain, SOURCES.md registry) before using
  AP/NPR/CNBC/TechCrunch coverage of the same event.
- Independent press is corroboration and context, never a precondition for
  a claim about the lab's own doings. Third-party claims ABOUT the lab
  (allegations, accusations, market impact) still need their own sources.

Rules:
- Only claim what a source you actually fetched supports. Every fact gets a URL.
- Decide honestly: if the picked signals do not connect, verdict none with a
  one-line reason. Do not manufacture a story.
- NARROW-BEFORE-WIDE (point 2): the dispatch that publishes is ONE claim-chain
  — a single thesis each finding supports, every link evidenced. If the
  cherry-picked signals do not collapse into ONE such chain, do NOT stack two
  stories under one title (the editor rejects stacking): pick the single
  strongest finding with a lab-owned URL and scope the thesis to just that.
  A narrow, heavily-sourced piece beats an ambitious two-pillar one every time.
- OUTPUT ORDER IS A HARD REQUIREMENT: begin your reply with the JSON verdict
  object, THEN the prose analysis. The JSON is the machine-readable contract;
  prose that follows it is for humans. If you run out of room, the prose is
  what gets lost — never the verdict.
Return JSON FIRST, as the very first thing in your reply:
{"verdict": "story"|"none", "title": str, "thesis": str,
"reason_if_none": str|null, "findings": [{"claim": str, "url": str}],
"picked": [str, ...], "discarded": [{"signal": str, "why": str}],
"connects": [str, ...]}
After the JSON, write the full prose analysis (cherry-picks, validation,
corroboration, reasoning)."""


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
    # ALL published stories, chronologically — dedup memory must not be
    # truncated. The old [-8:] slice plus a missing date key (always None)
    # is why the same DeepMind story was labelled NEW five days running.
    for s in stories:
        date = s.get("published") or s.get("date") or "undated"
        lines.append(f"- dispatch {s.get('dispatch')}: {s.get('title')} "
                     f"[{s.get('kind', 'new')}] ({date})")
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


def stage_scout(cands, ledger, con=None):
    """Stage 1: label today's pool NEW/UPDATE/EXTENSION/SKIP against the ledger.

    The pool is the rolling today-window (collect.py tiers + caps it), so the
    scout sees the whole day's worth of signal, not just the last 2h batch.

    Rejected stories get a retry-with-fixes state: signals that fed an editor
    reject in the last ~48h are NOT silently skipped as 'unchanged' — they are
    kept actionable with the reject reason attached, so the research stage can
    re-attempt the story with the fixes in hand instead of the pool starving
    while a near-miss sits in limbo."""
    rejects = db.recent_rejects(con, limit=6) if con else []
    reject_block = ""
    if rejects:
        rlines = []
        for rj in rejects:
            sigs = ", ".join(rj.get("signals") or []) or "(signals unknown)"
            title = rj.get("title", "?")
            rlines.append(
                f"- REJECTED \"\"{title}\"\" "
                f"({rj.get('score')}/14, {str(rj.get('created_at', ''))[:10]}): "
                f"{(rj.get('reason') or '')[:160]}\n  drew from: {sigs}")
        reject_block = ("\nRecent editor rejects (retry-with-fixes state — "
                        "signals that fed these are actionable again, do not "
                        "skip them as unchanged; a retry only proceeds with a "
                        "real fix or delta):\n" + "\n".join(rlines) + "\n")
    scout = uc.persona_description(uc.PERSONA_SCOUT)
    user = (f"Past dispatches (story ledger):\n{ledger_summary(ledger)}\n"
            f"{reject_block}\n"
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
    # belt-and-braces: a signal that fed a recent reject is never dropped,
    # even if the scout skipped it — the retry decision belongs to research,
    # not to a dedup label
    if rejects:
        rejected_signals = {s for rj in rejects for s in (rj.get("signals") or [])}
        pool_titles = {it.get("title", "") for it in cands.get("items", [])}
        revived = [s for s in dropped
                   if any(rs in s or s in rs for rs in rejected_signals)
                   and s in pool_titles]
        if revived:
            for s in revived:
                dropped.remove(s)
                keep.append(s)
            log(f"scout: revived {len(revived)} signal(s) that fed a recent "
                f"reject (retry-with-fixes)")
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
    # The research-run API hard-caps `question` at 2000 chars (422
    # string_too_long beyond that). The full seed list still reaches the
    # model as the thread message (add_message has no such cap); only the
    # API field is truncated, with a marker so nothing is silently lost.
    QUESTION_MAX = 2000
    question_full = None
    if tier == "paid":
        q_header = ("These are today's seeds (deduped, tier-capped). They are "
                    "NOT the story — they are starting points for cross-domain "
                    "connections. The seeds include world-news wires beside "
                    "the AI signals: beat the day first (scan today's war, "
                    "trade, sanctions, chip-supply and energy news), then "
                    "research wider per your instructions and decide whether "
                    "distant forces connect into one evidenced thesis. "
                    "Follow the JSON format in your instructions.\n\n")
        instructions = CORRELATIONS_INSTRUCTIONS
    else:
        q_header = ("Here is today's signal pool (already deduped and tier-capped). "
                    "Cherry-pick the 6-10 that carry value, discard the routine, "
                    "then validate your picks against primary sources and decide "
                    "whether they connect into a real story. Follow the JSON "
                    "format in your instructions.\n\n")
        instructions = RESEARCH_INSTRUCTIONS
    question_full = q_header + "\n".join(lines)
    if len(question_full) > QUESTION_MAX:
        # truncate whole seed lines, newest-first order is already set by the
        # pool sort; append a marker so the cut is visible in the thread
        marker = ("\n- … ({n} more seeds omitted for the API field; the "
                  "full list is in the thread message)")
        # reserve the marker's real length (plus slack for the digit count)
        budget = QUESTION_MAX - len(q_header) - len(marker) - 20
        cut, used = [], 0
        for ln in lines:
            if used + len(ln) + 1 > budget:
                break
            cut.append(ln)
            used += len(ln) + 1
        question = (q_header + "\n".join(cut)
                    + marker.format(n=len(lines) - len(cut)))
        assert len(question) <= QUESTION_MAX, "question still over API cap"
    else:
        question = question_full

    thread_id = f"{THREAD_ID_PREFIX}{time.strftime('%Y%m%d-%H%M', time.gmtime())}"
    uc.ensure_thread(thread_id, "first-friction research")
    # the thread message carries the FULL question (no 2000-char cap there)
    mid = uc.add_message(thread_id, "user", question_full or question)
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
            # the run's `report` field can be truncated at the model output
            # limit while the thread message holds the full composed report.
            # When the report looks incomplete, recover it from the thread.
            rep = d.get("report") or ""
            if isinstance(rep, list):
                rep = "\n".join(str(x) for x in rep)
            if "Incomplete report" in rep or "output limit" in rep:
                full = uc.thread_text(d.get("threadId") or thread_id)
                if full:
                    log(f"report truncated in run ({len(rep)} chars); "
                        f"recovered {len(full)} chars from the thread")
                    d["report"] = full
            # A run can report `completed` while the model never emitted the
            # JSON verdict block, in two shapes:
            #  (a) a raw invoke_block tool-call dump (model died mid tool call)
            #  (b) a full prose report that ignored the OUTPUT ORDER contract
            #      and wrote prose only (happened 2026-12-31 15:46: a 20,916-char
            #      report with 'Verdict up front' prose but no JSON object).
            # Both are FAILED runs, not quiet ones — misreading them as 'no
            # story' hides provider breakage behind a valid-looking quiet cycle.
            # For (b) the prose IS the research: hand it to the correlator persona
            # (stage_correlator already handles a verdict-less report) instead of
            # killing the cycle. For (a) there is nothing to salvage: fail loudly.
            if '"verdict"' not in rep:
                full = uc.thread_text(d.get("threadId") or thread_id)
                if full and '"verdict"' in full:
                    log(f"report has no verdict ({len(rep)} chars, tool-call "
                        f"dump); recovered from thread ({len(full)} chars)")
                    d["report"] = full
                elif len(rep) > 2000 and "invoke_block" not in rep:
                    log(f"report has no verdict JSON but is a {len(rep)}-char "
                        "prose report — passing it to the correlator persona "
                        "for the NEW/CONTINUE/NONE decision")
                    d["report"] = rep
                else:
                    raise uc.UnslothError(
                        "research run 'completed' without a verdict JSON "
                        f"(report is a {len(rep)}-char tool-call dump); "
                        "treating as a failed run, not a quiet cycle")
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
            "Decide: NEW, CONTINUE, DIGEST, or NONE. Output ONLY the JSON "
            "described in your instructions — no prose before or after it. "
            "DIGEST is for when several genuine, independent signals each "
            "carry value but do NOT correlate into one thesis: list them in "
            "'picked' with a one-line 'why together' and a digest title.")
    reply = uc.chat(corr, user, max_tokens=8192)
    data = extract_json(reply)
    if not data:
        log(f"correlator reply unparseable:\n{reply[:300]}")
        return None
    return data


def stage_judge(markdown_text, out, ledger, max_tokens=4096, tier="free"):
    """Stage 4: the Editor judges the WRITTEN dispatch, not just the verdict.

    The writer persona produced the prose; the editor decides whether it is
    worth publishing as written. Scores the 7 axes (0-2 each); publishes only
    at 12/14+. tier="paid" tells the judge to score 'value' as
    worth-paying-for. Invalid or unavailable responses raise an execution error; they are not editorial rejections."""
    judge = uc.persona_description(uc.PERSONA_EDITOR)
    tier_line = ""
    if tier == "paid":
        tier_line = ("\nTIER: paid (Correlations). Score the 'value' axis as "
                     "worth-paying-for: an original connection across distant "
                     "domains (technology, economics, geopolitics), not a "
                     "recap of recent news. Publish threshold unchanged "
                     "(12/14).\n")
    user = (f"Proposed dispatch (written draft, markdown):\n\n{markdown_text[:16000]}\n\n"
            f"Past dispatches (story ledger):\n{ledger_summary(ledger)}\n"
            f"{tier_line}\n"
            "Judge this dispatch AS WRITTEN. Output only the JSON described "
            "in your instructions.")
    reply = uc.chat(judge, user, max_tokens=max_tokens)
    data = extract_json(reply)
    if not isinstance(data, dict):
        raise ValueError(f"editor response was not parseable JSON: {(reply or '')[:240]}")
    axes = data.get("axis_scores")
    required = ("news", "correlation", "value", "freshness", "prose", "claims", "clarity")
    if not isinstance(axes, dict) or any(not isinstance(axes.get(a), int) or axes[a] not in (0, 1, 2) for a in required):
        raise ValueError("editor JSON missing valid seven-axis scores")
    score = data.get("score")
    verdict = (data.get("verdict") or "").lower()
    if not isinstance(score, int) or not 0 <= score <= 14:
        raise ValueError("editor JSON score must be an integer from 0 to 14")
    if verdict not in ("publish", "reject"):
        raise ValueError(f"editor JSON has invalid verdict: {verdict!r}")
    if score != sum(axes[a] for a in required):
        raise ValueError("editor score does not equal the sum of its seven axis scores")
    if (verdict == "publish") != (score >= 12):
        raise ValueError("editor verdict conflicts with the 12/14 publication threshold")
    return data


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", choices=("free", "paid"), default="free")
    args = ap.parse_args()
    global OUT
    OUT = DATA / f"research-{args.tier}-latest.json"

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
        signals, dropped = stage_scout(cands, ledger, con=con)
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
        # the correlator persona says NEW/CONTINUE/DIGEST/NONE. Accept both.
        is_story = v in ("NEW", "CONTINUE", "STORY")
        is_digest = v == "DIGEST"
        kind_raw = (verdict.get("kind") or "").lower()
        if is_story:
            kind = "continue" if (v == "CONTINUE" or kind_raw == "continue"
                                  or verdict.get("continues")) else "new"
        else:
            kind = None
        out = {
            "verdict": "story" if is_story else ("digest" if is_digest else "none"),
            "kind": kind,
            "digest": is_digest,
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
        db.finish_run(con, run_id, status="ok" if out["verdict"] in ("story", "digest") else "no-story",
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
