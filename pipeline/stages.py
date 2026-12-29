#!/usr/bin/env python3
"""stages.py — the cycle as an explicit state machine.

One cycle is a fixed sequence of stages with declared transitions, retry
semantics, and a structured record of what happened at each stage. The
stages themselves stay thin wrappers over the existing pipeline scripts and
personas; what changes is that the orchestration is now inspectable state
rather than bash line-ordering:

  collect -> scout -> research -> correlate -> draft(judge+revise)
          -> gate -> release -> render

Every transition is written to data/cycle-events.jsonl (one JSON object per
line: ts, cycle, stage, from, to, detail) and summarised in the runs table.
A stage failure never kills the cycle: it transitions to a terminal state
with the error, and the cycle ends with an explicit outcome — the same
guarantee cycle.sh gave, now with a machine-readable trail.

Usage (library): see run_cycle.py. This module holds the state machine so
the transitions are testable without running any pipeline stage.
"""
import json, datetime, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
EVENTS = ROOT / "data" / "cycle-events.jsonl"

# the canonical stage order
ORDER = ["collect", "scout", "research", "correlate", "draft",
         "gate", "release", "render"]

TERMINAL_OK = "done"
TERMINAL_FAIL = "failed"
TERMINAL_SKIP = "skipped"   # valid quiet outcome: no story, nothing to do


class StageError(Exception):
    """A stage failed. detail is carried into the event record."""


class Cycle:
    """State machine for one pipeline cycle.

    Stages advance in ORDER. A stage callable receives the cycle dict and
    may raise StageError (terminal for that stage), or return a dict of
    results merged into the cycle state, or None. A stage may also return
    the sentinel SKIP to mark the rest of the cycle as a quiet no-op."""

    def __init__(self, tier="free", events_path=None):
        self.tier = tier
        self.state = {"tier": tier, "stages": {}, "outcome": None}
        self.events_path = pathlib.Path(events_path) if events_path else EVENTS
        self._handlers = {}

    def stage(self, name):
        """Register a stage handler by name."""
        def deco(fn):
            self._handlers[name] = fn
            return fn
        return deco

    def emit(self, stage, frm, to, **detail):
        ev = {"ts": datetime.datetime.now(datetime.timezone.utc)
                           .isoformat(timespec="seconds"),
              "cycle": self.tier, "stage": stage, "from": frm, "to": to}
        ev.update(detail)
        self.events_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.events_path, "a") as f:
            f.write(json.dumps(ev) + "\n")
        return ev

    def run(self, max_stage=None):
        """Advance the machine. Returns the final state dict.

        max_stage: stop after this stage (for testing / partial runs)."""
        prev = None
        for name in ORDER:
            if prev == TERMINAL_SKIP:
                self.state["stages"][name] = {"status": TERMINAL_SKIP}
                self.emit(name, prev, TERMINAL_SKIP,
                          detail="quiet cycle: earlier stage produced nothing")
                continue
            handler = self._handlers.get(name)
            if handler is None:
                # no handler: stage not applicable to this run shape (e.g.
                # a --max-stage test run). Not a quiet cycle — just N/A.
                self.state["stages"][name] = {"status": "n/a"}
                self.emit(name, prev, "n/a", detail="no handler")
                continue
            self.emit(name, prev, "running")
            try:
                result = handler(self)
            except StageError as e:
                self.state["stages"][name] = {"status": TERMINAL_FAIL,
                                              "error": str(e)[:500]}
                self.emit(name, "running", TERMINAL_FAIL, error=str(e)[:500])
                prev = TERMINAL_FAIL
                break
            except Exception as e:   # unexpected: record, fail the stage
                self.state["stages"][name] = {"status": TERMINAL_FAIL,
                                              "error": f"{type(e).__name__}: {e}"[:500]}
                self.emit(name, "running", TERMINAL_FAIL,
                          error=f"{type(e).__name__}: {e}"[:500])
                prev = TERMINAL_FAIL
                break
            if result == "SKIP":
                self.state["stages"][name] = {"status": TERMINAL_SKIP}
                self.emit(name, "running", TERMINAL_SKIP)
                prev = TERMINAL_SKIP
                continue
            if isinstance(result, dict):
                self.state.update(result.get("state", {}))
                self.state["stages"][name] = {"status": TERMINAL_OK,
                                              **(result.get("info") or {})}
                self.emit(name, "running", TERMINAL_OK, **(result.get("info") or {}))
            else:
                self.state["stages"][name] = {"status": TERMINAL_OK}
                self.emit(name, "running", TERMINAL_OK)
            prev = TERMINAL_OK
            if max_stage and name == max_stage:
                break
        if prev == TERMINAL_SKIP:
            self.state["outcome"] = "quiet"
        elif prev == TERMINAL_FAIL:
            self.state["outcome"] = "failed"
        else:
            self.state["outcome"] = "ok"
        return self.state
