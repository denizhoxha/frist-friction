#!/usr/bin/env python3
"""draft.py — write the dispatch from the research verdict via personas.

Reads data/research-latest.json. No story verdict -> quiet no-op. A story
verdict -> the first-friction-writer persona writes the prose (numbered
citations, no filler), then the first-friction-editor persona judges the
WRITTEN text: publish at >=14/16, reject is final for that cycle.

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
DRAFTS.mkdir(parents=True, exist_ok=True)


def build_writer_input(research, findings):
    """Numbered findings + thesis for the writer persona."""
    lines = []
    for i, f in enumerate(findings, 1):
        claim = (f.get("claim") or "").strip()
        url = (f.get("url") or "").strip()
        lines.append(f"[{i}] {claim} — source: {url}")
    kind = research.get("kind") or "new"
    header = f"TITLE (proposed, may be improved): {research.get('title')}\n"
    header += f"KIND: {kind}"
    if kind == "continue" and research.get("continues"):
        header += f" (continues friction {int(research['continues']):03d})"
    header += "\n"
    if research.get("delta"):
        header += f"DELTA (what changed vs the prior dispatch): {research['delta']}\n"
    header += f"\nTHESIS: {research.get('thesis')}\n"
    return header + "\nFINDINGS:\n" + "\n".join(lines)


def write_with_writer(research, findings, tier="free"):
    """Ask the writer persona for the dispatch prose. Returns markdown or ''.

    free -> first-friction-writer (daily signals story)
    paid -> first-friction-correlations-writer (weekly Correlations piece)"""
    try:
        import unsloth_client as uc
        persona = (uc.PERSONA_CORRELATIONS_WRITER if tier == "paid"
                   else uc.PERSONA_WRITER)
        writer = uc.persona_description(persona)
        reply = uc.chat(writer, build_writer_input(research, findings),
                        max_tokens=12000, temperature=0.5)
    except Exception as e:
        print(f"[draft] writer unavailable: {e}")
        return ""
    # strip code fences if the model added them
    reply = re.sub(r"^```(?:markdown|md)?\s*", "", reply.strip())
    reply = re.sub(r"\s*```$", "", reply)
    if not reply.startswith("#"):
        print("[draft] writer output malformed; falling back")
        return ""
    return reply


def front_matter(num, research, tier="free"):
    kind = research.get("kind") or "new"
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


def judge_dispatch(markdown_text, research, tier="free"):
    """Run the Editor persona over the written dispatch (tier-aware)."""
    try:
        import research as R
        ledger = json.loads((DATA / "story-ledger.json").read_text())
        return R.stage_judge(markdown_text, research, ledger,
                             max_tokens=16000, tier=tier)
    except Exception as e:
        print(f"[draft] judge unavailable: {e}")
        return None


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
                     else DATA / "research-latest.json")
    if not research_path.exists():
        print(f"[draft] no research verdict at {research_path}; nothing to draft")
        return
    research = json.loads(research_path.read_text())

    if research.get("verdict") != "story":
        reason = research.get("reason_if_none") or research.get("reason") or "no story"
        print(f"[draft] research found no story ({reason}); skipping")
        return

    findings = research.get("findings") or []
    if not findings:
        print("[draft] story verdict but zero findings with receipts; skipping")
        return

    num = len(list(DRAFTS.glob("*.md"))) + 1
    title = research.get("title") or "Untitled story"
    kind = research.get("kind") or "new"
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:48] or "story"
    out = DRAFTS / f"{num:03d}-{slug}.md"

    body = write_with_writer(research, findings, tier=args.tier)
    if not body:
        print("[draft] writer persona unavailable — no mechanical fallback; "
              "this cycle publishes nothing")
        return

    # the Editor judge checks the WRITTEN text before it may publish
    judgment = judge_dispatch(body, research, tier=args.tier)
    if not judgment or (judgment.get("verdict") or "").lower() != "publish":
        score = (judgment or {}).get("score", "?")
        reason = (judgment or {}).get("reason", "judge unparseable")
        fixes = judgment.get("fixes") if judgment else []
        axes = (judgment or {}).get("axis_scores") or {}
        print(f"[draft] JUDGE REJECT ({score}): {reason}")
        for f in (fixes or [])[:6]:
            print(f"[draft]   fix: {f}")
        _record(con, args.run_id, score, "reject", reason, axes, fixes,
                title=title, tier=args.tier)
        research["verdict"] = "none"
        research["judge"] = judgment
        research["reason_if_none"] = f"editor reject: {reason}"
        (DATA / "research-latest.json").write_text(
            json.dumps(research, indent=1))
        return
    if judgment.get("title"):
        # editor renamed the title: rewrite the H1 and the slug
        body = re.sub(r"^# .+$", "# " + judgment["title"], body, count=1,
                      flags=re.M)
    out.write_text(front_matter(num, research, tier=args.tier) + body + "\n")
    research["judge"] = judgment
    (DATA / "research-latest.json").write_text(
        json.dumps(research, indent=1))
    _record(con, args.run_id, judgment.get("score"), "publish",
            judgment.get("reason", ""), judgment.get("axis_scores") or {},
            judgment.get("fixes") or [], title=judgment.get("title") or title,
            tier=args.tier, num=num, dispatch=str(out))
    print(f"[draft] wrote {out.relative_to(ROOT)} via writer persona "
          f"(tier={args.tier}), JUDGE PUBLISH ({judgment.get('score')}/16): "
          f"{research.get('title')}")


if __name__ == "__main__":
    main()
