#!/usr/bin/env python3
"""db.py — SQLite state for the first-friction pipeline.

One database (data/pipeline.db) replaces the scattered JSON state files:

  signals    every harvested item (dedup key, tier, first/last seen)
  stories    the story ledger — what has been published, by whom
  runs       one row per pipeline cycle: trigger, stage outcomes, verdict
  judge_rounds  every editor pass/reject with score and fixes

The JSON files (candidates.json, story-ledger.json) remain as DERIVED
exports for the persona prompts and the site — this module owns the truth,
the files are views. Usage:

  python3 pipeline/db.py stats     # quick sanity view of the database
"""
import json, sqlite3, pathlib, datetime, hashlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "pipeline.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS signals (
  key         TEXT PRIMARY KEY,          -- sha1(title+link)
  title       TEXT NOT NULL,
  link        TEXT NOT NULL,
  source      TEXT NOT NULL,
  tier        INTEGER NOT NULL DEFAULT 2,
  themes      TEXT NOT NULL DEFAULT '[]',
  summary     TEXT NOT NULL DEFAULT '',
  published   TEXT NOT NULL DEFAULT '',
  age_hours   REAL,
  first_seen  TEXT NOT NULL,             -- ISO utc
  last_seen   TEXT NOT NULL,
  in_pool     INTEGER NOT NULL DEFAULT 0,
  harvested   INTEGER NOT NULL DEFAULT 0 -- harvested at least once
);
CREATE INDEX IF NOT EXISTS idx_signals_pool ON signals(in_pool, tier);

CREATE TABLE IF NOT EXISTS stories (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  num         INTEGER,                   -- dispatch number (NULL = rejected)
  title       TEXT NOT NULL,
  slug        TEXT,
  kind        TEXT NOT NULL DEFAULT 'new',   -- new | continue
  continues   INTEGER,                   -- dispatch num this continues
  tier        TEXT NOT NULL DEFAULT 'free',  -- free | paid
  story_key   TEXT,
  summary     TEXT NOT NULL DEFAULT '',
  key_claims  TEXT NOT NULL DEFAULT '[]',
  sources     TEXT NOT NULL DEFAULT '[]',
  score       INTEGER,
  verdict     TEXT NOT NULL DEFAULT 'none',  -- published | rejected | none
  published   TEXT,
  created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS runs (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  started_at  TEXT NOT NULL,
  finished_at TEXT,
  trigger     TEXT NOT NULL DEFAULT 'cycle',  -- cycle | scheduler-free | scheduler-paid | manual
  tier        TEXT NOT NULL DEFAULT 'free',
  status      TEXT NOT NULL DEFAULT 'running', -- running | ok | failed | no-story
  collected   INTEGER NOT NULL DEFAULT 0,
  pool        INTEGER NOT NULL DEFAULT 0,
  scout_keep  INTEGER,
  research_id TEXT,
  thread_id   TEXT,
  verdict     TEXT,
  title       TEXT,
  dispatch    TEXT,
  error       TEXT
);

CREATE TABLE IF NOT EXISTS rejected_stories (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  title       TEXT NOT NULL,
  tier        TEXT NOT NULL DEFAULT 'free',
  score       INTEGER,
  reason      TEXT NOT NULL DEFAULT '',
  fixes       TEXT NOT NULL DEFAULT '[]',
  draft_path  TEXT,                  -- content/rejected/NNN-slug.md (survives)
  signals     TEXT NOT NULL DEFAULT '[]',  -- pool titles this story drew from
  created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS judge_rounds (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id      INTEGER REFERENCES runs(id),
  round       INTEGER NOT NULL DEFAULT 1,
  at          TEXT NOT NULL,
  score       INTEGER,
  verdict     TEXT NOT NULL,
  reason      TEXT NOT NULL DEFAULT '',
  axes        TEXT NOT NULL DEFAULT '{}',
  fixes       TEXT NOT NULL DEFAULT '[]'
);
"""


def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    # idempotent migration: release tracking (Buttondown draft state)
    cols = {r["name"] for r in con.execute("PRAGMA table_info(stories)")}
    if "released_at" not in cols:
        con.execute("ALTER TABLE stories ADD COLUMN released_at TEXT")
        con.commit()
    return con


def signal_key(title, link):
    return hashlib.sha1((title + link).encode()).hexdigest()


def upsert_signals(con, items, now_iso, harvested=True):
    """Insert/refresh harvested signals. Returns count written."""
    n = 0
    for it in items:
        title = (it.get("title") or "").strip()
        link = (it.get("link") or "").strip()
        if not title:
            continue
        key = signal_key(title, link)
        con.execute("""
            INSERT INTO signals (key, title, link, source, tier, themes, summary,
                                 published, age_hours, first_seen, last_seen, harvested)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(key) DO UPDATE SET
              last_seen=excluded.last_seen,
              harvested=excluded.harvested,
              age_hours=excluded.age_hours,
              summary=CASE WHEN excluded.summary != '' THEN excluded.summary ELSE signals.summary END
            """, (key, title, link, it.get("source", "?"), it.get("tier", 2),
                  json.dumps(it.get("themes") or []), it.get("summary", ""),
                  it.get("published", ""), it.get("age_hours"),
                  now_iso, now_iso, 1 if harvested else 0))
        n += 1
    con.commit()
    return n


def set_pool(con, keys):
    """Mark which signal keys are in the current working pool."""
    con.execute("UPDATE signals SET in_pool=0")
    con.executemany("UPDATE signals SET in_pool=1 WHERE key=?", [(k,) for k in keys])
    con.commit()


def pool_items(con, limit=60):
    """The working pool, tier-then-youngest first — same order collect.py used."""
    rows = con.execute("""
        SELECT title, link, source, tier, themes, summary, published, age_hours
        FROM signals WHERE in_pool=1
        ORDER BY tier, COALESCE(age_hours, 26), last_seen
        LIMIT ?""", (limit,)).fetchall()
    return [{"title": r["title"], "link": r["link"], "source": r["source"],
             "tier": r["tier"], "themes": json.loads(r["themes"]),
             "summary": r["summary"], "published": r["published"],
             "age_hours": r["age_hours"]} for r in rows]


def known_keys(con):
    return {r["key"] for r in con.execute("SELECT key FROM signals")}


def add_story(con, *, num=None, title, slug=None, kind="new", continues=None,
              tier="free", story_key=None, summary="", key_claims=None,
              sources=None, score=None, verdict="none", published=None):
    cur = con.execute("""
        INSERT INTO stories (num, title, slug, kind, continues, tier, story_key,
                             summary, key_claims, sources, score, verdict,
                             published, created_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
        num, title, slug, kind, continues, tier, story_key, summary,
        json.dumps(key_claims or []), json.dumps(sources or []), score,
        verdict, published, datetime.datetime.now(datetime.timezone.utc)
        .isoformat(timespec="seconds")))
    con.commit()
    return cur.lastrowid


def ledger(con):
    """The ledger dict shape the personas have always received."""
    rows = con.execute("""
        SELECT num, title, slug, kind, continues, tier, story_key AS story,
               summary AS story_summary, key_claims, sources, score, verdict,
               published, released_at, created_at
        FROM stories WHERE verdict='published' AND num IS NOT NULL
        ORDER BY created_at""").fetchall()
    stories = []
    for r in rows:
        stories.append({
            "dispatch": r["num"], "title": r["title"], "slug": r["slug"],
            "kind": r["kind"], "continues": r["continues"], "tier": r["tier"],
            "story": r["story"], "story_summary": r["story_summary"],
            "key_claims": json.loads(r["key_claims"]),
            "sources": json.loads(r["sources"]), "score": r["score"],
            # a real date for the dedup memory: published, else release, else
            # row creation (the old rows had published=NULL everywhere)
            "published": (r["published"] or (r["released_at"] or "")[:10]
                          or (r["created_at"] or "")[:10]),
        })
    return {"stories": stories}


def start_run(con, trigger="cycle", tier="free"):
    cur = con.execute("""
        INSERT INTO runs (started_at, trigger, tier, status)
        VALUES (?, ?, ?, 'running')""", (
        datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        trigger, tier))
    con.commit()
    return cur.lastrowid


def finish_run(con, run_id, **fields):
    allowed = {"finished_at", "status", "collected", "pool", "scout_keep",
               "research_id", "thread_id", "verdict", "title", "dispatch", "error"}
    sets = {k: v for k, v in fields.items() if k in allowed}
    if not sets:
        return
    sets.setdefault("finished_at",
                   datetime.datetime.now(datetime.timezone.utc)
                   .isoformat(timespec="seconds"))
    cols = ", ".join(f"{k}=?" for k in sets)
    con.execute(f"UPDATE runs SET {cols} WHERE id=?", (*sets.values(), run_id))
    con.commit()


def add_judge_round(con, run_id, score, verdict, reason="", axes=None, fixes=None):
    con.execute("""
        INSERT INTO judge_rounds (run_id, round, at, score, verdict, reason,
                                  axes, fixes)
        VALUES (?,?,?,?,?,?,?,?)""", (
        run_id,
        (con.execute("SELECT COUNT(*) FROM judge_rounds WHERE run_id=?",
                    (run_id,)).fetchone()[0]) + 1,
        datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        score, verdict, reason, json.dumps(axes or {}), json.dumps(fixes or [])))
    con.commit()


def add_rejected_story(con, *, title, tier="free", score=None, reason="",
                       fixes=None, draft_path=None, signals=None):
    con.execute("""
        INSERT INTO rejected_stories (title, tier, score, reason, fixes,
                                      draft_path, signals, created_at)
        VALUES (?,?,?,?,?,?,?,?)""", (
        title, tier, score, reason[:600], json.dumps(fixes or []),
        draft_path, json.dumps(signals or []),
        datetime.datetime.now(datetime.timezone.utc)
        .isoformat(timespec="seconds")))
    con.commit()


def recent_rejects(con, limit=5):
    """Recent editor rejects with their fixes — fed forward as writer
    constraints and scout retry context. Newest first."""
    rows = con.execute("""
        SELECT title, tier, score, reason, fixes, draft_path, signals,
               created_at
        FROM rejected_stories ORDER BY id DESC LIMIT ?""", (limit,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["fixes"] = json.loads(d["fixes"] or "[]")
        d["signals"] = json.loads(d["signals"] or "[]")
        out.append(d)
    return out


def stats():
    con = connect()
    out = {}
    for t in ("signals", "stories", "runs", "judge_rounds"):
        out[t] = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    out["in_pool"] = con.execute(
        "SELECT COUNT(*) FROM signals WHERE in_pool=1").fetchone()[0]
    out["published"] = con.execute(
        "SELECT COUNT(*) FROM stories WHERE verdict='published'").fetchone()[0]
    con.close()
    return out


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "stats":
        print(json.dumps(stats(), indent=1))
    else:
        connect()
        print(f"initialised {DB}")
