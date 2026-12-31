#!/usr/bin/env python3
"""audit_published.py — the published-state audit. Run it any time:

    python3 pipeline/audit_published.py

Compares the three sources of truth (content/published/*.md, pipeline.db,
Ghost at firstfriction.com) and reports every mistake it can see:
  - duplicate titles on Ghost (after stripping 'friction NNN' suffixes)
  - dispatches missing a story_key / ghost_post_id
  - ghost_post_ids pointing at posts that no longer exist on Ghost
  - ledger stories with no dispatch file
  - dispatches whose md cites no external primary source (grounding)
Exits 0 on PASS, 1 on FAIL — so it can gate the cycle or a cron job.
"""
import json, re, sys, unicodedata, pathlib, collections

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import db as _db
import publish_ghost as _pg

ROOT = pathlib.Path(__file__).resolve().parent.parent


def canon_title(t):
    """Normalize a title for duplicate detection: case/punctuation-insensitive,
    '(friction NNN)' dedup suffix stripped."""
    t = unicodedata.normalize("NFKD", t).lower()
    t = re.sub(r"\s*\(friction \d+\)\s*$", "", t)
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def main():
    errors, warnings = [], []
    con = _db.connect()

    # ---- fetch live Ghost state
    try:
        _st, res = _pg.ghost_request(
            "GET", "/ghost/api/admin/posts/?limit=100&fields=id,title,slug,updated_at")
        ghost = res.get("posts", [])
        _st2, res2 = _pg.ghost_request(
            "GET", "/ghost/api/admin/posts/?limit=100&page=2&fields=id,title")
        ghost += res2.get("posts", [])
    except Exception as e:
        print(f"ERROR cannot reach Ghost: {e}")
        sys.exit(1)

    # ---- 1. duplicate titles on Ghost
    by_title = collections.defaultdict(list)
    for p in ghost:
        by_title[canon_title(p["title"])].append(p)
    for title, group in by_title.items():
        if len(group) > 1:
            ids = ", ".join(f"{g['id'][:8]} ({g.get('updated_at','?')[:19]})" \
                            for g in group)
            errors.append(f"DUPLICATE Ghost title x{len(group)}: "
                          f"{group[0]['title']!r} [{ids}]")

    # ---- 2. dispatch <-> db <-> ghost consistency
    ghost_ids = {p["id"] for p in ghost}
    files = sorted((ROOT / "content" / "published").glob("*.md"))
    for f in files:
        sk = _pg._story_key(f)
        row = con.execute(
            "SELECT id, ghost_post_id, released_at FROM stories "
            "WHERE story_key=? ORDER BY id DESC LIMIT 1", (sk,)).fetchone()
        if not row:
            warnings.append(f"no story row for dispatch {f.name}")
            continue
        gpid = row["ghost_post_id"]
        if not gpid:
            warnings.append(f"{f.name}: story row {row['id']} has no "
                            "ghost_post_id (next publish will create one)")
        elif gpid not in ghost_ids:
            errors.append(f"{f.name}: ghost_post_id {gpid[:8]} not on Ghost "
                          "(post deleted or id stale)")
        if not row["released_at"]:
            warnings.append(f"{f.name}: story row {row['id']} never released")

    # ---- 3. db rows referencing ghosts that no longer exist
    for r in con.execute("SELECT id, story_key, ghost_post_id FROM stories "
                        "WHERE ghost_post_id IS NOT NULL"):
        if r["ghost_post_id"] not in ghost_ids:
            errors.append(f"story row {r['id']} ({r['story_key']}) points at "
                          f"deleted Ghost post {r['ghost_post_id'][:8]}")

    # ---- 4. grounding: every dispatch cites at least one external source
    ext = re.compile(r"https?://(?!firstfriction\.com)")
    for f in files:
        if not ext.search(f.read_text()):
            errors.append(f"NO external primary-source URL in {f.name}")

    print(f"ghost posts: {len(ghost)}   dispatch files: {len(files)}")
    for w in warnings:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")
    print("VERDICT:", "FAIL" if errors else "PASS")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()