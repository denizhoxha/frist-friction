#!/usr/bin/env python3
"""release.py — the cycle's final release step.

Turns a gate-passing dispatch in content/published/ into a Buttondown DRAFT
via publish.py, at most once per dispatch. Release state lives in pipeline.db
(stories.released_at), never in the markdown — the .md files are the site's
source of truth and must not be mutated by the release step.

Sending is ALWAYS Deniz's manual action in Buttondown; this creates drafts
only, never sends.

Usage:
  release.py <dispatch.md> --check   # exit 0 if not yet released
  release.py <dispatch.md>           # release (create Buttondown draft)
"""
import sys, pathlib, subprocess, datetime, os

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import db


def story_key(path):
    """Stable identity of a dispatch: its filename stem, e.g.
    '005-frontier-closes-along-lines' -> num 5, slug 'frontier-...'."""
    stem = pathlib.Path(path).stem
    m = __import__("re").match(r"^(\d+)-(.+)$", stem)
    return (int(m.group(1)), m.group(2)) if m else (None, stem)


def story_key_str(path):
    """Canonical story_key STRING: zero-padded num-slug ('015-the-permission-
    layer-...'). MUST match publish_ghost._story_key — the two used to write
    different formats ('15-...' vs '015-...'), so ghost_post_id lookups missed
    and re-published the same dispatch as new posts every cycle."""
    stem = pathlib.Path(path).stem
    m = __import__("re").match(r"^(\d+)-(.+)$", stem)
    return f"{int(m.group(1)):03d}-{m.group(2)}" if m else stem


def _match(con, key):
    """Find the story row for a dispatch key. story_key column was added
    after several stories were recorded (all NULL), so match on num OR the
    slug appearing in the title/slug, falling back to exact stem."""
    num, slug = key
    # Exact stem first: story_key is num-slug, the true identity of a
    # dispatch. Matching on num alone conflates every dispatch numbered 001.
    # The stored key is the CANONICAL zero-padded form ('015-slug'), matching
    # publish_ghost._story_key — an unpadded lookup silently missed and let
    # the same dispatch re-publish every cycle.
    canonical = f"{num:03d}-{slug}" if num is not None else slug
    row = con.execute(
        "SELECT id, released_at FROM stories WHERE story_key=? "
        "ORDER BY id DESC LIMIT 1", (canonical,)).fetchone()
    if row:
        return row
    if num is not None:
        row = con.execute(
            "SELECT id, released_at FROM stories WHERE num=? "
            "ORDER BY id DESC LIMIT 1", (num,)).fetchone()
        if row:
            return row
    # slug words appear in the title for numbered dispatches
    words = [w for w in slug.split("-") if len(w) > 4][:3]
    if words:
        like = "%" + "%".join(words) + "%"
        row = con.execute(
            "SELECT id, released_at FROM stories WHERE title LIKE ? "
            "ORDER BY id DESC LIMIT 1", (like,)).fetchone()
        if row:
            return row
    return None


def already_released(con, key):
    row = _match(con, key)
    return row["released_at"] if row and row["released_at"] else None


def mark_released(con, key, buttondown_id):
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    row = _match(con, key)
    if not row:
        print(f"[release] WARNING: no story row matches {key}; "
              "release not recorded (will retry next cycle)")
        return False
    con.execute("UPDATE stories SET released_at=? WHERE id=?", (now, row["id"]))
    # persist the key so future lookups are exact (canonical padded form;
    # never overwrite an existing key — rows may already carry one)
    stem = "-".join(f"{x:03d}" if isinstance(x, int) else str(x) for x in key)
    con.execute("UPDATE stories SET story_key=? WHERE id=? "
                "AND (story_key IS NULL OR story_key='')",
                (stem, row["id"]))
    con.commit()
    return True


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check = "--check" in sys.argv
    if not args:
        print("usage: release.py <dispatch.md> [--check]"); return 2
    path = args[0]
    con = db.connect()
    key = story_key(path)
    prev = already_released(con, key)
    if check:
        if prev:
            print(f"[release] {key}: already released {prev}; skip")
            return 1
        print(f"[release] {key}: not yet released")
        return 0
    if prev:
        print(f"[release] {key}: already released {prev}; skip")
        return 1
    env = {**os.environ, "HOME": "/Users/bluebirddoodle"}
    r = subprocess.run([sys.executable, "pipeline/publish.py", path],
                       capture_output=True, text=True, env=env, cwd=ROOT)
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    if r.returncode != 0:
        print(f"[release] {key}: publish.py failed ({r.returncode}); not marked")
        return r.returncode
    # extract the Buttondown id from publish.py output
    # ("DRAFT created: em_1srsfbjmp29vrtg3fvrve68k00 — subject" or older
    #  "news_..." / numeric ids)
    m = __import__("re").search(r"(?:em|news)_\w+|\b\d{8,}\b", r.stdout)
    bid = m.group(0) if m else ""
    if mark_released(con, key, bid):
        print(f"[release] {key[1]}: released as Buttondown draft "
              f"{bid or '(id unknown)'} — send is Deniz's manual action")
    return 0


if __name__ == "__main__":
    sys.exit(main())
