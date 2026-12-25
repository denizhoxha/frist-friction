#!/usr/bin/env python3
"""ledger_update.py — record freshly drafted stories into pipeline.db.

Runs after draft.py in cycle.sh. The stories table is the dedup memory the
scout and correlator personas read (db.ledger()), so a story only re-appears
when there is a real delta — never as a re-run of old news.

draft.py already records each judge round + story row as it works; this pass
is the safety net that promotes any draft that reached content/drafts/ but
has no story row yet (e.g. drafted by hand or by an older code path).
"""
import json, re, pathlib, sys, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
DRAFTS = ROOT / "content" / "drafts"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import db


def main():
    con = db.connect()
    have = {r["title"] for r in con.execute("SELECT title FROM stories")}
    added = 0
    for d in sorted(DRAFTS.glob("*.md")):
        text = d.read_text()
        m = re.search(r"^# (.+)$", text, re.M)
        if not m:
            continue
        title = m.group(1).strip()
        if title in have:
            continue
        kind_m = re.search(r"^story_kind: (\w+)", text, re.M)
        tier_m = re.search(r"^tier: (\w+)", text, re.M)
        cont_m = re.search(r"Continues friction (\d+)", text)
        num_m = re.match(r"(\d+)", d.stem)
        db.add_story(con,
                     num=int(num_m.group(1)) if num_m else None,
                     title=title,
                     slug=d.stem.split("-", 1)[-1],
                     kind=kind_m.group(1) if kind_m else "new",
                     continues=int(cont_m.group(1)) if cont_m else None,
                     tier=tier_m.group(1) if tier_m else "free",
                     verdict="published",
                     published=datetime.date.today().isoformat())
        have.add(title)
        added += 1
        print(f"[ledger] recorded: {title}")
    con.close()
    if not added:
        print("[ledger] nothing new to record")


if __name__ == "__main__":
    main()
