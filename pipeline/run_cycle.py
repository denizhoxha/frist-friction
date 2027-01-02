#!/usr/bin/env python3
"""run_cycle.py — the 2h cycle as a Python state machine.

Replaces cycle.sh as the launchd entry point. Same stages, same behaviour,
plus: explicit stage transitions (pipeline/stages.py), a structured event
trail (data/cycle-events.jsonl), and a single explicit outcome line at the
end. cycle.sh is kept as a thin shim for manual runs.

Usage:
  run_cycle.py [free|paid] [--max-stage NAME] [--dry-run]

Exit codes: 0 = cycle completed (including quiet outcomes),
1 = a stage failed (the failing stage is in the event trail).
"""
import argparse, json, os, pathlib, re, subprocess, sys, datetime

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stages

ROOT = HERE.parent
os.environ.setdefault("HOME", "/Users/bluebirddoodle")
PY = sys.executable
LOG = ROOT / "data" / "cycle.log"
LOCK = ROOT / "data" / "cycle.lock"


def acquire_lock():
    """Single-instance guard: one cycle at a time, free or paid.

    Overlapping triggers (scheduler retries, manual + scheduled) used to
    orphan each other's deep-research runs. The lock holds the pid + start
    time; a stale lock (dead pid) is reclaimed. Returns True when held.
    """
    for _ in range(2):  # second pass retries after reclaiming a stale lock
        try:
            fd = os.open(str(LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            pid_alive = True
            try:
                pid = int(LOCK.read_text().strip().split()[0])
                os.kill(pid, 0)
            except (ValueError, IndexError):
                pid_alive = False          # unreadable lock: treat as stale
            except ProcessLookupError:
                pid_alive = False          # recorded pid is dead: stale
            except PermissionError:
                pid_alive = True           # pid exists, just not ours
            except OSError:
                pid_alive = True
            if pid_alive:
                return False
            try:
                LOCK.unlink()
            except OSError:
                return False
            continue
        with os.fdopen(fd, "w") as f:
            f.write(f"{os.getpid()} "
                    f"{datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}\n")
        return True
    return False


def release_lock():
    try:
        LOCK.unlink()
    except OSError:
        pass


def logline(msg):
    """Human-readable log line (the old cycle.log stays grep-able)."""
    with open(LOG, "a") as f:
        f.write(msg + "\n")
    print(msg, flush=True)


def run_script(script, *args):
    """Run a pipeline script; raise stages.StageError with its output tail."""
    r = subprocess.run([PY, str(HERE / script), *args],
                       capture_output=True, text=True,
                       env={**os.environ, "HOME": "/Users/bluebirddoodle"})
    for ln in (r.stdout + r.stderr).splitlines():
        logline(ln)
    if r.returncode != 0:
        raise stages.StageError(f"{script} exited {r.returncode}")
    return r.stdout


def research_snapshot_path(tier, root=ROOT):
    """Return the isolated research snapshot for one publication tier."""
    return pathlib.Path(root) / "data" / f"research-{tier}-latest.json"


def _research_done_for_today(tier, events_path=None, now=None):
    """Reuse research only when today's completion event names this tier's
    snapshot. Legacy events without an artifact identity are not resumable."""
    import datetime as _dt
    today = (now or _dt.datetime.now(_dt.timezone.utc)).strftime("%Y-%m-%d")
    events = pathlib.Path(events_path) if events_path else ROOT / "data" / "cycle-events.jsonl"
    expected = str(research_snapshot_path(tier))
    try:
        with events.open() as f:
            for line in f:
                try:
                    ev = json.loads(line)
                except Exception:
                    continue
                if (ev.get("stage") == "research" and ev.get("to") == "done"
                        and ev.get("cycle") == tier
                        and str(ev.get("ts", "")).startswith(today)
                        and ev.get("research_file") == expected
                        and research_snapshot_path(tier).is_file()):
                    return True
    except OSError:
        pass
    return False


def should_draft(verdict, dry=False):
    """Both single-story and multi-signal digest verdicts are writer inputs."""
    return not dry and verdict in ("story", "digest")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tier", nargs="?", choices=("free", "paid"), default="free")
    ap.add_argument("--max-stage", default=None, choices=stages.ORDER)
    ap.add_argument("--dry-run", action="store_true",
                    help="run collect+scout only; no research, draft or release")
    args = ap.parse_args()

    if not acquire_lock():
        # another cycle is already running — exit quietly, not an error:
        # a quiet skip is the correct outcome for an overlapping trigger.
        print(f"[cycle] another cycle is already running (lock: {LOCK}); "
              f"skipping this trigger")
        return 0
    try:
        return _run(args)
    finally:
        release_lock()


def _run(args):
    logline(f"=== cycle({args.tier}) "
            f"{datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')} ===")

    cyc = stages.Cycle(tier=args.tier)
    dry = args.dry_run

    @cyc.stage("collect")
    def s_collect(c):
        out = run_script("collect.py")
        m = re.search(r"pool (\d+) \(tier1=(\d+) tier2=(\d+) tier3=(\d+)\)", out)
        info = {}
        if m:
            info = {"pool": int(m.group(1)), "tier1": int(m.group(2)),
                    "tier2": int(m.group(3)), "tier3": int(m.group(4))}
        return {"info": info}

    @cyc.stage("scout")
    def s_scout(c):
        if dry:
            return "SKIP"
        # scout runs inside research.py; nothing to do standalone
        return {"info": {"note": "scout runs inside the research run"}}

    @cyc.stage("research")
    def s_research(c):
        if dry:
            return "SKIP"
        # Resume-aware: if a prior attempt of THIS cycle already finished the
        # research stage (event trail says so), reuse its verdict instead of
        # re-running the deep-research run.
        if _research_done_for_today(c.tier):
            logline("[cycle] research already done this cycle; reusing verdict")
        else:
            run_script("research.py", "--tier", c.tier)
        vpath = research_snapshot_path(c.tier)
        verdict = "none"
        title = None
        if vpath.exists():
            d = json.loads(vpath.read_text())
            verdict = d.get("verdict") or "none"
            title = d.get("title")
        return {"info": {"verdict": verdict, "title": title,
                         "research_file": str(vpath)},
                "state": {"verdict": verdict}}

    @cyc.stage("correlate")
    def s_correlate(c):
        # the correlator verdict is embedded in the research stage output
        return {"info": {"verdict": c.state.get("verdict", "none")}}

    @cyc.stage("draft")
    def s_draft(c):
        if not should_draft(c.state.get("verdict"), dry=dry):
            return "SKIP"
        run_script("draft.py", "--tier", c.tier,
                   "--verdict", str(research_snapshot_path(c.tier)))
        return {}

    @cyc.stage("gate")
    def s_gate(c):
        if dry:
            return "SKIP"
        drafts = sorted((ROOT / "content" / "drafts").glob("*.md"))
        published, quarantined = [], []
        for d in drafts:
            r = subprocess.run([PY, str(HERE / "verify_draft.py"), str(d)],
                               capture_output=True, text=True,
                               env={**os.environ, "HOME": "/Users/bluebirddoodle"})
            for ln in r.stdout.splitlines():
                logline(ln)
            if r.returncode == 0:
                d.rename(ROOT / "content" / "published" / d.name)
                published.append(d.name)
            else:
                d.rename(ROOT / "content" / "quarantine" / d.name)
                quarantined.append(d.name)
                logline(f"[cycle] QUARANTINED (lint): {d.name}")
        if published or quarantined:
            run_script("ledger_update.py")
        return {"info": {"published": published, "quarantined": quarantined}}

    @cyc.stage("release")
    def s_release(c):
        if dry:
            return "SKIP"
        released = 0
        for d in sorted((ROOT / "content" / "published").glob("*.md")):
            chk = subprocess.run([PY, str(HERE / "release.py"), str(d), "--check"],
                                 capture_output=True, text=True,
                                 env={**os.environ, "HOME": "/Users/bluebirddoodle"})
            if chk.returncode != 0:
                logline(chk.stdout.strip())
                continue
            r = subprocess.run([PY, str(HERE / "release.py"), str(d)],
                               capture_output=True, text=True,
                               env={**os.environ, "HOME": "/Users/bluebirddoodle"})
            for ln in r.stdout.splitlines():
                logline(ln)
            if r.returncode == 0:
                released += 1
        if released:
            logline(f"[cycle({c.tier})] RELEASED {released} dispatch(es) "
                    f"to Buttondown drafts (send is manual)")
        else:
            logline(f"[cycle({c.tier})] quiet release: nothing new to ship")
        # second channel: mirror gate-passed dispatches to the Ghost site
        # (firstfriction.com). Idempotent — updates existing posts, never
        # duplicates. Failure here must not fail the cycle.
        try:
            g = subprocess.run(
                [PY, str(HERE / "publish_ghost.py")],
                capture_output=True, text=True,
                env={**os.environ, "HOME": "/Users/bluebirddoodle"})
            for ln in g.stdout.splitlines():
                logline(ln)
            if g.returncode != 0:
                logline(f"[cycle({c.tier})] ghost sync failed: "
                        f"{g.stderr.strip()[-200:]}")
        except Exception as e:
            logline(f"[cycle({c.tier})] ghost sync error: {e}")
        return {"info": {"released": released}}

    @cyc.stage("render")
    def s_render(c):
        if dry:
            return "SKIP"
        # The handcrafted static site is sunset: Ghost (firstfriction.com) is the
        # publishing channel now. The render stage is retained (stages.ORDER still
        # lists it) but is a no-op — there is no static site to regenerate.
        logline("[cycle] render stage skipped — handcrafted site sunset "
                "(Ghost is the channel)")
        return {}

    state = cyc.run(max_stage=args.max_stage)
    outcome = state["outcome"]
    logline(f"[cycle({args.tier})] outcome={outcome} "
            f"stages={{{', '.join(f'{k}:{v['status']}' for k, v in state['stages'].items())}}}")
    logline(f"[cycle({args.tier})] done "
            f"{datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}")
    return 0 if outcome != "failed" else 1


if __name__ == "__main__":
    sys.exit(main())
