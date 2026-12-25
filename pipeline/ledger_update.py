#!/usr/bin/env python3
"""ledger_update.py — record freshly drafted stories in data/story-ledger.json.

Runs after draft.py in cycle.sh, before the gate moves drafts to published/.
The ledger is what the scout and correlator personas read to decide whether a
signal is NEW, an UPDATE/EXTENSION of a past story, or a SKIP — so a story
only re-appears when there is a real delta, never as a re-run of old news.
"""
import json, re, pathlib, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DRAFTS = ROOT / "content" / "drafts"
LEDGER = DATA / "story-ledger.json"


def main():
    try:
        ledger = json.loads(LEDGER.read_text())
    except Exception:
        ledger = {"stories": []}
    known = {s.get("title") for s in ledger.get("stories", [])}

    added = 0
    for d in sorted(DRAFTS.glob("*.md")):
        text = d.read_text()
        m = re.search(r"^# (.+)$", text, re.M)
        if not m:
            continue
        title = m.group(1).strip()
        if title in known:
            continue
        kind_m = re.search(r"^story_kind: (\w+)", text, re.M)
        cont_m = re.search(r"Continues friction (\d+)", text)
        ledger.setdefault("stories", []).append({
            "dispatch": int(d.stem.split("-")[0]),
            "title": title,
            "kind": kind_m.group(1) if kind_m else "new",
            "continues": int(cont_m.group(1)) if cont_m else None,
            "date": datetime.date.today().isoformat(),
        })
        known.add(title)
        added += 1
        print(f"[ledger] recorded: {title}")

    LEDGER.write_text(json.dumps(ledger, indent=1))
    if not added:
        print("[ledger] nothing new to record")


if __name__ == "__main__":
    main()
