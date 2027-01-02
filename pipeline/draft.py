#!/usr/bin/env python3
"""draft.py — write the dispatch from the research verdict via personas.

Reads data/research-latest.json. No story verdict -> quiet no-op. A story
verdict -> the first-friction-writer persona writes the prose (numbered
citations, no filler), then the first-friction-editor persona judges the
WRITTEN text: publish at >=12/14, reject is final for that cycle.

Prose is never hand-written and never template-assembled: the writer persona
is the only authoring path (AGENTS.md).

Usage: python3 pipeline/draft.py [--tier free|paid] [--verdict path]
"""
import json, re, datetime, pathlib, sys, argparse

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import db

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DRAFTS = ROOT / "content" / "drafts"
REJECTED = ROOT / "content" / "rejected"
PENDING_REVIEW = ROOT / "content" / "pending-review"
REJECTED.mkdir(parents=True, exist_ok=True)
DRAFTS.mkdir(parents=True, exist_ok=True)
PENDING_REVIEW.mkdir(parents=True, exist_ok=True)

MAX_REVISE_ROUNDS = 2   # writer gets this many judge->revise->judge loops


def _trace(event, **fields):
    """Append compact model-call diagnostics without storing prompts or prose."""
    record = {
        "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "event": event,
        **fields,
    }
    try:
        with (DATA / "draft-events.jsonl").open("a") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError as e:
        print(f"[draft] trace write failed: {e}")



def build_writer_input(research, findings, rejects=None):
    """Build a source-linked evidence brief; never invent missing excerpts."""
    sources = research.get("sources") or []
    by_url = {s.get("url", "").strip(): s for s in sources
              if isinstance(s, dict) and s.get("url")}
    lines = []
    for i, f in enumerate(findings, 1):
        claim = (f.get("claim") or "").strip()
        url = (f.get("url") or "").strip()
        source = by_url.get(url, {})
        title = (source.get("title") or f.get("source_title") or "").strip()
        excerpt = (source.get("snippet") or source.get("excerpt") or source.get("description") or f.get("excerpt") or "").strip()
        supports = (f.get("supports") or f.get("evidence") or "").strip()
        limits = (f.get("limitations") or f.get("does_not_establish") or "").strip()
        lines.append(f"[{i}] CLAIM: {claim}\n    SOURCE TITLE: {title or '(not supplied)'}\n    PRIMARY URL: {url or '(missing)'}\n    SOURCE EXCERPT: {excerpt or '(no excerpt supplied in research artifact)'}\n    WHAT IT SUPPORTS: {supports or '(not separately specified; infer only from the excerpt)'}\n    LIMITS / NOT ESTABLISHED: {limits or '(not specified; do not infer beyond source text)'}")
    kind = research.get("kind") or "new"
    header = f"TITLE (proposed, may be improved): {research.get('title')}\nKIND: {kind}"
    if kind == "continue" and research.get("continues"):
        header += f" (continues friction {int(research['continues']):03d})"
    header += "\n"
    if research.get("delta"):
        header += f"DELTA (what changed vs the prior dispatch): {research['delta']}\n"
    header += f"\nTHESIS: {research.get('thesis')}\n"
    if research.get("verdict") == "digest":
        header += ("\nSHAPE: DIGEST — this dispatch covers SEVERAL independent signals, not one story. "
                   "Structure: one short section per picked signal, each with its own primary-source receipts, "
                   "then ONE closing paragraph with the connective judgment. Do NOT force a single thesis "
                   "across unrelated signals.\nPICKED SIGNALS (with why-they-belong-together):\n"
                   + "\n".join(
                       f"- {p.get('signal', p) if isinstance(p, dict) else p}"
                       + (f" — {p.get('why')}" if isinstance(p, dict) and p.get('why') else "")
                       for p in (research.get("picked") or [])) + "\n")
    if rejects:
        header += "\nRECENT EDITOR REJECTS — do not repeat these fault classes:\n" + "\n".join(
            f"- REJECTED ({rj.get('score')}/14) {rj.get('title', '?')}: {rj.get('reason', '')[:200]}\n  fixes: {'; '.join((rj.get('fixes') or [])[:4])}" for rj in rejects)
    return header + "\nFINDINGS — STRUCTURED EVIDENCE BRIEF (absence of an excerpt means the claim is not fully evidenced):\n" + "\n".join(lines)


def build_revise_input(draft, judgment, max_fixes=3):
    """The revision brief: the draft as written + the editor's TOP fixes.

    The writer addresses every fix, keeps what works, and re-outputs the
    complete revised dispatch markdown.

    Point-1 sharpening: six competing fix demands is why revisions kept
    missing — the model patches the cheapest fixes and the expensive axes
    (claims/correlation) stay broken. So: rank the fixes by the
    axes they touch, lead with the LOWEST-SCORING axes, and hand the writer
    at most max_fixes surgical items plus the axis scoreboard."""
    fixes = judgment.get("fixes") or []
    axes = judgment.get("axis_scores") or {}
    # rank axes worst-first; a fix mentioning a weak axis outranks one that
    # doesn't (simple keyword overlap between fix text and axis name)
    weak = sorted((a for a, v in axes.items() if v <= 1),
                  key=lambda a: axes[a])

    def fix_rank(f):
        t = (f or "").lower()
        return -sum(1 for a in weak if a in t or a.rstrip("s") in t)

    ranked = sorted(fixes, key=fix_rank)
    top = ranked[:max_fixes]
    fl = "\n".join(f"{i}. {f}" for i, f in enumerate(top, 1))
    axis_line = ""
    if axes:
        parts = [f"{a}={axes[a]}" for a in
                 ("news", "correlation", "value", "freshness",
                  "prose", "claims", "clarity") if a in axes]
        axis_line = ("\nEDITOR AXIS SCORES (0-2 each; the weak axes are why "
                     "this was rejected — fix those first): "
                     + ", ".join(parts) + "\n")
    dropped = len(fixes) - len(top)
    dropped_line = (f"\n({dropped} further fixes exist but are secondary — "
                    f"address the top {len(top)} above; do not let them "
                    f"displace the weak axes.)\n" if dropped > 0 else "")
    return (f"The Editor rejected your draft and returned these fixes:\n\n"
            f"REASON: {judgment.get('reason', '')}\n"
            f"{axis_line}\n"
            f"FIXES (ranked — the first ones carry the most points):\n{fl}\n"
            f"{dropped_line}\n"
            f"YOUR DRAFT (revise it):\n\n{draft}\n\n"
            f"Address EVERY fix listed above. Keep everything that works — "
            f"this is a revision, not a rewrite. Output the complete revised "
            f"dispatch markdown only, same format contract.")


FORMAT_CONTRACT = """
FORMAT CONTRACT (the mechanical gate enforces every line — violations
quarantine the draft even if the editor scored it publishable):
- Every sourced fact paragraph ends with its numbered citation [n].
- YOUR OWN INTERPRETATION must be labeled: render it as a blockquote that
  begins with \"> Judgment:\" (e.g. \"> Judgment: the title is the substance.
  ...\" or \"> Judgment, not sourced fact: ...\"). A plain paragraph with no
  citation FAILS the gate — there is no third option.
- Every [n] you cite must exist in the numbered Sources list; every source
  you list must be cited at least once. Exactly one '## Sources' heading.
- Source selection: a lab's own page about its own model/product/release is
  the primary source — prefer it over press coverage of the same event.
  Personal blogs, domain experts and influencers are legitimate sources when
  they carry real analysis — cite what supports the claim, not where it came
  from.
- COMPLETE THE PIECE: the draft must end with its closing paragraph and the
  full numbered Sources list. A draft that stops mid-sentence or leaves out
  the Sources section is rejected by the mechanical gate before the editor
  sees it.
"""


def _is_truncated(md):
    """True when the draft's last prose line has no terminal punctuation —
    the writer hit its token budget mid-sentence. Mirrors the gate's
    'truncated' rule in verify_draft.py."""
    body = re.split(r"^#{1,3}\s*Sources\b", md, flags=re.M)[0]
    lines = [ln.strip() for ln in body.splitlines()
             if ln.strip() and not ln.strip().startswith("#")]
    if not lines:
        return False
    last = lines[-1]
    return (len(last) > 40
            and not last.endswith((".", "!", "?", '"', "\u2019"))
            and not last.startswith(("-", "|", ">", "1.", "*"))
            and not re.match(r"^\d+\.\s*https?://", last))


def complete_truncated(writer_system, md, research=None, findings=None,
                       rejects=None, tier="free"):
    """Fresh continuation call: hand the truncated draft back to the writer
    in a NEW session and ask it to finish from exactly where it stopped.
    Returns the completed markdown, or '' when the continuation fails."""
    import unsloth_client as uc
    prompt = (
        "Your previous output was cut off mid-sentence by the token limit. "
        "Continue the dispatch EXACTLY from where it stopped — do not "
        "restart, do not repeat any sentence already written, do not add a "
        "preamble. Finish the final paragraph, write the closing 'what it "
        "means / what to watch' paragraph, then output the complete numbered "
        "Sources list ('## Sources' heading with '1. URL' lines) for every "
        "source cited in the piece.\n\n"
        "DRAFT SO FAR (truncated):\n\n" + md + "\n\n"
        "Output ONLY the missing continuation: the rest of the final "
        "paragraph, the closing paragraph, and the Sources list.")
    try:
        # NOTE: the Splash provider ignores enable_thinking:false — reasoning
        # tokens count against max_tokens and routinely exceed 10k, which is
        # why 8000/12000 budgets returned empty content (finish_reason:
        # length). Budgets sized for reasoning + answer.
        reply = uc.chat(writer_system, prompt + FORMAT_CONTRACT,
                        max_tokens=20000, temperature=0.3)
    except Exception as e:
        print(f"[draft] truncation continuation failed: {e}")
        return ""
    cont = _clean_writer_reply(reply)
    if not cont:
        print("[draft] continuation malformed; draft stays truncated")
        return ""
    # merge: everything already written, then the continuation. If the
    # continuation restarted the piece (has its own H1 and a Sources list),
    # prefer the complete restart over a stitched fragment.
    if re.search(r"^# .+$", cont, flags=re.M) and "## Sources" in cont:
        merged = cont
    else:
        merged = md.rstrip() + "\n" + cont.lstrip()
    if _is_truncated(merged):
        print("[draft] continuation still truncated; the gate will catch it")
    return merged


def _clean_writer_reply(reply):
    """Normalize a writer reply: strip code fences and any prose preamble
    before the markdown H1. Returns '' only when no heading exists at all."""
    reply = re.sub(r"^```(?:markdown|md)?\s*", "", reply.strip())
    reply = re.sub(r"\s*```$", "", reply)
    if reply.startswith("#"):
        return reply
    # models sometimes preface the dispatch with a sentence ("Here is the
    # dispatch:"). Recover by finding the first markdown H1 line.
    m = re.search(r"^# .+$", reply, flags=re.M)
    if m:
        print("[draft] writer preamble stripped; recovered H1")
        return reply[m.start():]
    print(f"[draft] writer output malformed (no H1 found); "
          f"head: {reply[:120]!r}")
    return ""


def write_two_shots(research, findings, tier="free", rejects=None):
    """Point-4: two independent drafts, the editor picks the stronger.

    One-shot + revise anchors the model on its own structure — a stacked
    draft rarely un-stacks under revision. Two independent draws at higher
    temperature, judged once, converts 'fix this weak draft' into 'pick the
    better of two'. Returns (best_markdown, best_judgment) or ('', None).
    """
    import unsloth_client as uc
    persona = (uc.PERSONA_CORRELATIONS_WRITER if tier == "paid"
               else uc.PERSONA_WRITER)
    writer = uc.persona_description(persona)
    drafts = []
    for i, temp in enumerate((0.5, 0.8), 1):
        import time
        started = time.monotonic()
        _trace("writer_start", tier=tier, mode="independent", draw=i, temperature=temp)
        try:
            reply = uc.chat(writer,
                            build_writer_input(research, findings, rejects)
                            + FORMAT_CONTRACT,
                            max_tokens=30000, temperature=temp)
        except Exception as e:
            _trace("writer_error", tier=tier, mode="independent", draw=i,
                   elapsed_ms=int((time.monotonic()-started)*1000), error=str(e)[:500])
            print(f"[draft] two-shot: draw {i} unreachable: {e}")
            continue
        cleaned = _clean_writer_reply(reply)
        _trace("writer_complete", tier=tier, mode="independent", draw=i,
               elapsed_ms=int((time.monotonic()-started)*1000),
               chars=len(reply or ""), parsed=bool(cleaned),
               truncated=bool(cleaned and _is_truncated(cleaned)))
        if cleaned:
            if _is_truncated(cleaned):
                # fresh-session continuation: finish the piece from exactly
                # where the writer stopped, instead of judging a stub
                print(f"[draft] two-shot: draw {i} truncated; completing "
                      f"it in a fresh continuation call")
                cleaned = complete_truncated(writer, cleaned, research,
                                             findings, rejects,
                                             tier=tier) or cleaned
            drafts.append(cleaned)
        else:
            print(f"[draft] two-shot: draw {i} malformed; continuing with "
                  f"the others")
    if not drafts:
        return "", None
    if len(drafts) == 1:
        # one draw only — judge it through the normal loop downstream
        return drafts[0], None
    # judge both, keep the higher score (tie -> first draw)
    best, best_j = "", None
    for i, d in enumerate(drafts, 1):
        j = judge_dispatch(d, research, tier=tier)
        score = (j or {}).get("score") or 0
        print(f"[draft] two-shot: draw {i} scored {score}/14")
        if best_j is None or score > (best_j.get("score") or 0):
            best, best_j = d, j
    return best, best_j


def write_with_writer(research, findings, tier="free", rejects=None,
                      attempts=2):
    """Ask the writer persona for the dispatch prose. Returns markdown or ''.

    free -> first-friction-writer (daily signals story)
    paid -> first-friction-correlations-writer (weekly Correlations piece)

    A malformed reply is retried once (the Splash model occasionally returns
    a preamble or a truncated draft); the error message distinguishes
    'persona unreachable' from 'output malformed' so the log tells the truth.
    """
    last = ""
    for attempt in range(1, attempts + 1):
        try:
            import unsloth_client as uc
            persona = (uc.PERSONA_CORRELATIONS_WRITER if tier == "paid"
                       else uc.PERSONA_WRITER)
            writer = uc.persona_description(persona)
            reply = uc.chat(writer, build_writer_input(research, findings,
                                                       rejects)
                            + FORMAT_CONTRACT,
                            max_tokens=30000, temperature=0.5)
        except Exception as e:
            print(f"[draft] writer persona unreachable "
                  f"(attempt {attempt}/{attempts}): {e}")
            last = ""
            continue
        cleaned = _clean_writer_reply(reply)
        if cleaned:
            if _is_truncated(cleaned):
                print(f"[draft] writer truncated (attempt {attempt}); "
                      f"completing in a fresh continuation call")
                cleaned = complete_truncated(writer, cleaned, research,
                                             findings, rejects,
                                             tier=tier) or cleaned
            return cleaned
        last = "malformed"
        print(f"[draft] retrying writer (attempt {attempt}/{attempts})")
    if last == "malformed":
        print("[draft] writer output malformed after retries; "
              "this cycle publishes nothing")
    return ""


def revise_with_writer(draft, judgment, tier="free", attempts=2):
    """Retry transient revision failures; raise instead of silently ending."""
    import time
    import unsloth_client as uc
    persona = (uc.PERSONA_CORRELATIONS_WRITER if tier == "paid" else uc.PERSONA_WRITER)
    writer = uc.persona_description(persona)
    last_error = "malformed revision response"
    for attempt in range(1, attempts + 1):
        started = time.monotonic()
        _trace("revision_start", tier=tier, attempt=attempt)
        try:
            reply = uc.chat(writer, build_revise_input(draft, judgment) + FORMAT_CONTRACT, max_tokens=30000, temperature=0.4)
            cleaned = _clean_writer_reply(reply)
            if cleaned:
                _trace("revision_complete", tier=tier, attempt=attempt, elapsed_ms=int((time.monotonic()-started)*1000), chars=len(reply or ""), parsed=True)
                if _is_truncated(cleaned):
                    cleaned = complete_truncated(writer, cleaned, None, None, None, tier=tier) or cleaned
                return cleaned
            last_error = "malformed response: no markdown H1"
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"
        _trace("revision_error", tier=tier, attempt=attempt, elapsed_ms=int((time.monotonic()-started)*1000), error=last_error[:500])
        print(f"[draft] revision attempt {attempt}/{attempts} failed: {last_error}")
    raise RuntimeError(f"revision failed after {attempts} attempts: {last_error}")


def front_matter(num, research, tier="free"):
    kind = research.get("kind") or "new"
    if research.get("verdict") == "digest":
        kind = "digest"   # multi-signal dispatch: distinct story_kind
    today = datetime.date.today().isoformat()
    return "\n".join([
        "---",
        f"dispatch: friction {num:03d}",
        f"tier: {tier}",
        "status: draft",
        f"story_kind: {kind}",
        f"generated: {today}",
        "---",
        "",
    ])


def judge_dispatch(markdown_text, research, tier="free", attempts=2):
    """Run the Editor; transient and malformed responses are not rejections."""
    import time
    last_error = "unknown editor failure"
    for attempt in range(1, attempts + 1):
        started = time.monotonic()
        _trace("editor_start", tier=tier, chars=len(markdown_text), attempt=attempt)
        try:
            import research as R
            ledger_path = DATA / "story-ledger.json"
            ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else {"stories": []}
            result = R.stage_judge(markdown_text, research, ledger,
                                   max_tokens=16000, tier=tier)
            _trace("editor_complete", tier=tier, attempt=attempt,
                   elapsed_ms=int((time.monotonic()-started)*1000),
                   parsed=True, verdict=result.get("verdict"),
                   score=result.get("score"))
            return result
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            _trace("editor_error", tier=tier, attempt=attempt,
                   elapsed_ms=int((time.monotonic()-started)*1000),
                   error=last_error[:500])
            print(f"[draft] editor attempt {attempt}/{attempts} failed: {last_error}")
    return {"_status": "error", "error": last_error}


def _record(con, run_id, score, verdict, reason, axes, fixes, *,
            title=None, tier="free", num=None, dispatch=None):
    """Persist a judge round (+ a story row) into pipeline.db."""
    try:
        if run_id:
            db.add_judge_round(con, run_id, score, verdict, reason, axes, fixes)
        db.add_story(con, num=num, title=title or "(untitled)", tier=tier,
                     score=score, verdict=("published" if verdict == "publish"
                                           else "rejected"),
                     summary=reason[:400])
    except Exception as e:
        print(f"[draft] db record failed: {e}")


# Story-identity tokens: the entities a re-titled dispatch about the SAME
# event keeps sharing. Title word-overlap alone is too weak (the same
# DeepMind cryptanalysis story was titled five different ways), and single
# generic words over-match ('memory' appears in unrelated AI-econ stories).
# The mechanical signal is an EVENT CLUSTER: a story about one event keeps
# naming the same objects/actions even when the headline is reworded and the
# vendor is named by different brands (DeepMind vs Google) or not at all.
EVENT_CLUSTERS = {
    # the Dec 2026 cryptanalysis-guardrail event, titled five ways
    "crypto-guardrail": {"cryptanalysis", "gemini", "encryption",
                         "guardrail", "prohibited-use", "deepmind",
                         "google", "safeguard", "ban"},
    # the DRAM/memory-supply event — requires a supply-side term, so
    # 'Memory inflates, capability deflates' (a model-behaviour story)
    # does NOT collide with 'The Memory Turn: a DRAM price forecast'
    "memory-supply": {"dram", "export-control", "memory bill",
                      "memory prices", "memory scarcity"},
    # the safety-eval event (Reflection ISE + AA index)
    "safety-evals": {"safety-eval", "safety eval"},
    # the LM Studio agent event
    "lm-studio": {"lm-studio"},
}


def _clusters(title):
    t = (title or "").lower()
    return {c for c, kws in EVENT_CLUSTERS.items()
            if any(kw in t for kw in kws)}


def _same_story(a, b):
    """Do two proposed titles describe the same story? Two signals, either
    of which is decisive:
      1. a shared EVENT CLUSTER — both titles name objects/actions from the
         same real-world event (cryptanalysis/gemini/guardrail/...);
      2. significant-word overlap >= 0.45 of the smaller title (rewordings
         of the same headline)."""
    import unicodedata
    def words(s):
        s = unicodedata.normalize("NFKD", s.lower())
        return {w for w in re.findall(r"[a-z0-9]+", s) if len(w) > 4}
    if _clusters(a) & _clusters(b):
        return True
    wa, wb = words(a), words(b)
    if not wa or not wb:
        return False
    return len(wa & wb) / min(len(wa), len(wb)) >= 0.45


def duplicate_of(ledger, title, kind):
    """The published story this title duplicates, if any.

    HARDENED: a CONTINUE is no longer automatically exempt. The old rule let
    the same story re-ship forever as CONTINUE (five DeepMind cryptanalysis
    dispatches shipped because the correlator kept labelling the same event
    'continue'). A CONTINUE is now allowed ONLY when it carries a real delta
    AND the story has not already been continued more than CONTINUE_MAX times.
    A NEW verdict for the same story is always the bug this guards against."""
    for s in ledger.get("stories", []):
        if _same_story(s.get("title") or "", title or ""):
            return s
    return None


# A single story may ship as CONTINUE at most this many times. Beyond that the
# event is exhausted for the newsletter's cadence — re-covering it again is
# noise, not reporting. Set generously: a genuinely evolving story (a regulation
# that moves through drafts) can continue a few times; five ways to say the same
# announcement cannot.
CONTINUE_MAX = 2


def continue_count(ledger, title):
    """How many published dispatches already cover this same story (by event
    cluster / title overlap)? Used to cap CONTINUEs mechanically."""
    n = 0
    for s in ledger.get("stories", []):
        if _same_story(s.get("title") or "", title or ""):
            n += 1
    return n


def _has_real_delta(research):
    """A CONTINUE must name what changed. A delta that is empty, a placeholder,
    or merely re-states the thesis is not a delta."""
    delta = (research.get("delta") or "").strip()
    if len(delta) < 40:
        return False
    low = delta.lower()
    # a delta that just says 'nothing new' or 'same as before' is not a delta
    if low.startswith(("no ", "none", "same", "unchanged", "n/a", "null")):
        return False
    return True


def _recover_findings(research):
    """When the verdict JSON lost its findings array but the run still fetched
    real sources, rebuild findings from those sources instead of dropping a
    genuine story. The deep-research run records every page it actually
    fetched (url + title + snippet); a finding is a claim the piece can make
    that a fetched source supports. We synthesise one finding per fetched
    source, using the source's own title/snippet as the claim text, so the
    writer has grounded material with real URLs — the grounding gate still
    requires each to be cited in the prose.

    Returns a list of {claim, url} dicts, or [] when there is nothing to
    recover from."""
    sources = research.get("sources") or []
    out = []
    for s in sources:
        if isinstance(s, dict):
            url = (s.get("url") or "").strip()
            if not url:
                continue
            title = (s.get("title") or "").strip()
            snippet = (s.get("snippet") or "").strip()
            claim = title or snippet[:160]
            if not claim:
                continue
            out.append({"claim": claim, "url": url})
        elif isinstance(s, str) and s.strip():
            out.append({"claim": s.strip()[:160], "url": s.strip()})
    return out


def main():
    """Draft from the research verdict (data/research-latest.json).

    The writer persona writes the prose (numbered citations, no filler, no
    disclaimers); no mechanical fallback — writer down means nothing ships.
    --tier paid marks the frontmatter and raises the editor's bar
    (Correlations standard). No story -> quiet no-op.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", choices=("free", "paid"), default="free")
    ap.add_argument("--verdict", default=None,
                    help="path to the research verdict JSON")
    ap.add_argument("--run-id", type=int, default=None,
                    help="runs row in pipeline.db to attach judge rounds to")
    args = ap.parse_args()

    con = db.connect()
    research_path = (pathlib.Path(args.verdict) if args.verdict
                     else DATA / f"research-{args.tier}-latest.json")
    # Backward compatibility for manually-created legacy runs.
    if not research_path.exists() and not args.verdict:
        research_path = DATA / "research-latest.json"
    if not research_path.exists():
        print(f"[draft] no research verdict at {research_path}; nothing to draft")
        return
    research = json.loads(research_path.read_text())

    if research.get("verdict") not in ("story", "digest"):
        reason = research.get("reason_if_none") or research.get("reason") or "no story"
        print(f"[draft] research found no story ({reason}); skipping")
        return
    is_digest = research.get("verdict") == "digest"
    if is_digest:
        print("[draft] DIGEST verdict: writing a multi-signal dispatch "
              "(one section per picked signal, one connective judgment)")

    findings = research.get("findings") or []
    if not findings:
        # The verdict JSON can lose its findings array (truncation / malformed
        # block) even when the run fetched real sources. Recover findings from
        # the fetched sources rather than silently dropping a genuine story;
        # only skip when there is genuinely nothing grounded to write from.
        recovered = _recover_findings(research)
        if recovered:
            print(f"[draft] verdict had 0 findings but {len(recovered)} fetched "
                  "sources — recovering findings from the run's sources")
            findings = recovered
            research["findings"] = recovered
            research_path.write_text(
                json.dumps(research, indent=1))
        else:
            print("[draft] story verdict but zero findings and no fetchable "
                  "sources; skipping")
            return

    # dispatch numbers count PUBLISHED dispatches. The old code counted the
    # drafts folder, which the gate empties every cycle — so every dispatch
    # was numbered 001 and the ledger's dedup memory was meaningless.
    pub_nums = [int(p.stem.split("-", 1)[0])
                for p in (ROOT / "content" / "published").glob("*.md")
                if p.stem.split("-", 1)[0].isdigit()]
    num = (max(pub_nums) if pub_nums else 0) + 1
    title = research.get("title") or "Untitled story"
    kind = research.get("kind") or "new"
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:48] or "story"
    out = DRAFTS / f"{num:03d}-{slug}.md"

    # Resume a draft whose previous Writer/Editor call failed.
    pending_resume_path = None
    pending_body = None
    for candidate in sorted(PENDING_REVIEW.glob(f"*-{slug}.md")):
        raw = candidate.read_text()
        candidate_body = re.sub(r"\A---\n.*?\n---\n\n", "", raw,
                                count=1, flags=re.S)
        candidate_title = re.search(r"^#\s+(.+)$", candidate_body, re.M)
        if candidate_title and _same_story(candidate_title.group(1), title):
            pending_resume_path, pending_body = candidate, candidate_body
            print(f"[draft] resuming pending draft -> {candidate}")
            break

    # mechanical duplicate guard: persona dedup is advisory. A story already
    # published under a similar title ships ONLY as CONTINUE — and only when
    # the CONTINUE carries a real delta and the story is not already exhausted
    # (CONTINUE_MAX). A NEW verdict for the same story is a pipeline bug, never
    # a dispatch. (This is the belt-and-braces under the scout/correlator: five
    # DeepMind cryptanalysis dispatches shipped because the ledger the personas
    # saw was broken and CONTINUEs were uncapped.)
    # DIGEST is exempt: a multi-signal dispatch is not a re-run of any single
    # story — its duplicate check is per-signal at the scout, not per-title here.
    dup = None if is_digest else duplicate_of(db.ledger(con), title, kind)
    if dup:
        is_continue = (kind or "new").lower() == "continue"
        real_delta = _has_real_delta(research)
        n_prior = continue_count(db.ledger(con), title)
        if is_continue and real_delta and n_prior <= CONTINUE_MAX:
            print(f"[draft] CONTINUE allowed: '{title}' continues dispatch "
                  f"{dup.get('dispatch')} ({n_prior} prior covering "
                  f"dispatches, cap {CONTINUE_MAX})")
        else:
            why = []
            if not is_continue:
                why.append("NEW verdict for an already-published story")
            if not real_delta:
                why.append("no real delta named")
            if n_prior > CONTINUE_MAX:
                why.append(f"story already continued {n_prior}x (cap "
                           f"{CONTINUE_MAX})")
            print(f"[draft] DUPLICATE GUARD: '{title}' matches published "
                  f"dispatch {dup.get('dispatch')} '{dup.get('title')}' — "
                  f"skipping ({'; '.join(why)})")
            research["verdict"] = "none"
            research["reason_if_none"] = (
                f"duplicate of published dispatch {dup.get('dispatch')}: "
                f"{dup.get('title')} ({'; '.join(why)})")
            research_path.write_text(
                json.dumps(research, indent=1))
            return

    rejects = db.recent_rejects(con, limit=4)

    # --- continue-from-saved-draft: if a REJECTED story in the db matches
    # this verdict (same title thread), resume from the saved draft + its
    # fix-list instead of re-rolling the writer from scratch. The deep
    # research cost is already paid; the fixes are the map.
    prior = None
    pre_judgment = None
    for rj in rejects:
        if (rj.get("draft_path") and pathlib.Path(rj["draft_path"]).exists()
                and _same_story(rj.get("title", ""), title)):
            prior = rj
            break
    if pending_body:
        body = pending_body
    elif prior:
        body = pathlib.Path(prior["draft_path"]).read_text()
        print(f"[draft] continuing rejected draft {prior['draft_path']} "
              f"({prior.get('score')}/14) with its fix-list")
    else:
        # point-4: two independent draws, the editor picks the stronger —
        # converts 'revise this stacked draft' into 'pick the better one'.
        # Falls back to the single-draw path when a draw is malformed.
        body, pre_judgment = write_two_shots(research, findings,
                                             tier=args.tier, rejects=rejects)
        if not body:
            print("[draft] no dispatch written (see writer messages above) "
                  "— no mechanical fallback; this cycle publishes nothing")
            return

    # --- judge -> revise loop. A 11/14 with five surgical fixes is one
    # revision away from publishable; discarding it (the old behaviour) is
    # why cycles produced nothing. Max MAX_REVISE_ROUNDS revise rounds.
    # point-4: when the two-shot pick already produced a judgment, reuse it
    # as round 1 instead of re-judging the same text.
    round_no = 1
    judgment = pre_judgment
    while True:
        if judgment is None:
            judgment = judge_dispatch(body, research, tier=args.tier)
        if judgment and judgment.get("_status") == "error":
            pending = pending_resume_path or (PENDING_REVIEW / f"{num:03d}-{slug}.md")
            pending.write_text(front_matter(num, research, tier=args.tier) + body + "\n")
            _trace("dispatch_pending", tier=args.tier, reason="editor_error", path=str(pending), error=judgment.get("error", "")[:500])
            print(f"[draft] editor unavailable; preserved draft for retry -> {pending}")
            return
        pub = bool(judgment) and (judgment.get("verdict") or "").lower() == "publish"
        if pub:
            break
        score = (judgment or {}).get("score", "?")
        reason = (judgment or {}).get("reason", "judge unparseable")
        fixes = judgment.get("fixes") if judgment else []
        print(f"[draft] JUDGE REJECT round {round_no} ({score}): {reason}")
        for f in (fixes or [])[:6]:
            print(f"[draft]   fix: {f}")
        if round_no > MAX_REVISE_ROUNDS:
            print(f"[draft] revise budget exhausted after {round_no} round(s)")
            break
        try:
            revised = revise_with_writer(body, judgment or {}, tier=args.tier)
        except Exception as exc:
            pending = pending_resume_path or (PENDING_REVIEW / f"{num:03d}-{slug}.md")
            pending.write_text(front_matter(num, research, tier=args.tier) + body + "\n")
            _trace("dispatch_pending", tier=args.tier, reason="revision_error", path=str(pending), error=str(exc)[:500])
            print(f"[draft] revision failed; preserved current draft -> {pending}")
            return
        round_no += 1
        print(f"[draft] revise round {round_no - 1} applied; re-judging")
        body = revised
        judgment = None   # force a fresh judge of the REVISED text; otherwise
                          # the loop re-prints the stale pre-revision judgment

    if not (judgment and (judgment.get("verdict") or "").lower() == "publish"):
        if pending_resume_path and pending_resume_path.exists():
            pending_resume_path.unlink()
        score = (judgment or {}).get("score", "?")
        reason = (judgment or {}).get("reason", "judge unparseable")
        fixes = judgment.get("fixes") if judgment else []
        axes = (judgment or {}).get("axis_scores") or {}
        # never trash a near-miss: the draft + its fix-list are archived and
        # recorded, so the next cycle can continue from them
        rej_path = REJECTED / f"{num:03d}-{slug}.md"
        rej_path.write_text(front_matter(num, research, tier=args.tier)
                            + body + "\n")
        pool_signals = research.get("picked") or []
        db.add_rejected_story(con, title=title, tier=args.tier, score=score,
                              reason=reason, fixes=fixes or [],
                              draft_path=str(rej_path), signals=pool_signals)
        _record(con, args.run_id, score, "reject", reason, axes, fixes,
                title=title, tier=args.tier)
        research["verdict"] = "none"
        research["judge"] = judgment
        research["reason_if_none"] = f"editor reject: {reason}"
        research_path.write_text(
            json.dumps(research, indent=1))
        try:
            shown = rej_path.relative_to(ROOT)
        except ValueError:
            shown = rej_path
        print(f"[draft] archived rejected draft -> {shown} "
              f"(recorded in db for the next cycle)")
        return
    if judgment.get("title"):
        # editor renamed the title: rewrite the H1 and the slug
        body = re.sub(r"^# .+$", "# " + judgment["title"], body, count=1,
                      flags=re.M)
    out.write_text(front_matter(num, research, tier=args.tier) + body + "\n")
    if pending_resume_path and pending_resume_path.exists():
        pending_resume_path.unlink()
    research["judge"] = judgment
    research_path.write_text(
        json.dumps(research, indent=1))
    _record(con, args.run_id, judgment.get("score"), "publish",
            judgment.get("reason", ""), judgment.get("axis_scores") or {},
            judgment.get("fixes") or [], title=judgment.get("title") or title,
            tier=args.tier, num=num, dispatch=str(out))
    try:
        shown = out.relative_to(ROOT)
    except ValueError:
        shown = out
    print(f"[draft] wrote {shown} via writer persona "
          f"(tier={args.tier}), JUDGE PUBLISH ({judgment.get('score')}/14): "
          f"{research.get('title')}")


if __name__ == "__main__":
    main()
