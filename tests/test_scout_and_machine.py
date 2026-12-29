"""Tests for scout retry-with-fixes and the cycle state machine."""
import json, sys, pathlib
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))


def test_scout_revives_signals_that_fed_a_reject(sandbox, stub_client):
    import research as R
    sandbox["db"].add_rejected_story(
        sandbox["con"], title="Amazon opens the catalog", tier="free",
        score=13, reason="negative-existence claims", fixes=["x"],
        signals=["Amazon Shopping Through Instinct [email]"])
    stub_client.responses = [("Label each signal", json.dumps({"labels": [
        {"signal": "Amazon Shopping Through Instinct [email]",
         "verdict": "SKIP", "delta": None, "relates_to": None},
        {"signal": "Unrelated Thing [email]", "verdict": "NEW",
         "delta": None, "relates_to": None}]}))]
    cands = {"items": [
        {"title": "Amazon Shopping Through Instinct [email]", "source": "email"},
        {"title": "Unrelated Thing [email]", "source": "email"}]}
    keep, dropped = R.stage_scout(cands, {"stories": []}, con=sandbox["con"])
    assert "Amazon Shopping Through Instinct [email]" in keep
    assert "Unrelated Thing [email]" in keep
    assert dropped == []


def test_scout_prompt_contains_reject_block(sandbox, stub_client):
    import research as R
    sandbox["db"].add_rejected_story(
        sandbox["con"], title="Old reject", tier="free", score=12,
        reason="r", fixes=["f"], signals=["Sig A [email]"])
    stub_client.responses = [("Label each signal", json.dumps({"labels": []}))]
    R.stage_scout({"items": []}, {"stories": []}, con=sandbox["con"])
    assert "REJECTED" in stub_client.calls[0]["user"]
    assert "retry-with-fixes" in stub_client.calls[0]["user"]


def test_scout_without_con_still_works(sandbox, stub_client):
    import research as R
    stub_client.responses = [("Label each signal", json.dumps({"labels": [
        {"signal": "X [email]", "verdict": "NEW"}]}))]
    keep, _ = R.stage_scout({"items": [{"title": "X [email]"}]},
                            {"stories": []})
    assert keep == ["X [email]"]


# --- state machine -------------------------------------------------------

def test_state_machine_happy_path(sandbox):
    import stages
    cyc = stages.Cycle(tier="test", events_path=sandbox["events"])
    order = []

    @cyc.stage("collect")
    def a(c):
        order.append("collect")
        return {"info": {"pool": 10}}

    @cyc.stage("scout")
    def b(c):
        order.append("scout")

    cyc.run()
    # stages without handlers skip; the ones present ran in order
    assert order == ["collect", "scout"]
    assert cyc.state["outcome"] == "ok"
    assert cyc.state["stages"]["collect"]["pool"] == 10


def test_state_machine_skip_propagates(sandbox):
    import stages
    cyc = stages.Cycle(tier="test", events_path=sandbox["events"])

    @cyc.stage("collect")
    def a(c):
        return "SKIP"

    @cyc.stage("research")
    def r(c):
        raise AssertionError("must not run after SKIP")

    state = cyc.run()
    assert state["outcome"] == "quiet"
    # stages after the SKIP are recorded as skipped (or n/a if no handler)
    assert state["stages"]["research"]["status"] in ("skipped", "n/a")


def test_state_machine_stage_failure_is_terminal_but_recorded(sandbox):
    import stages
    cyc = stages.Cycle(tier="test", events_path=sandbox["events"])

    @cyc.stage("collect")
    def a(c):
        raise stages.StageError("feed down")

    @cyc.stage("research")
    def r(c):
        raise AssertionError("must not run after failure")

    state = cyc.run()
    assert state["outcome"] == "failed"
    assert "feed down" in state["stages"]["collect"]["error"]


def test_events_jsonl_written(sandbox):
    import stages
    cyc = stages.Cycle(tier="test", events_path=sandbox["events"])

    @cyc.stage("collect")
    def a(c):
        return {"info": {"pool": 3}}

    cyc.run(max_stage="collect")
    events = [json.loads(l) for l in
              open(sandbox["events"]).read().splitlines()]
    stages_seen = [e["stage"] for e in events]
    assert "collect" in stages_seen
    assert all("ts" in e and "from" in e and "to" in e for e in events)


# --- truncated-report recovery: the run's report field can be cut at the
# model output limit while the thread message holds the full report. The poll
# loop must recover it from the thread instead of losing the verdict. ---
# NOTE: these do NOT use stub_client — that fixture replaces the whole
# unsloth_client module with a stub lacking research_status/thread_text.

def _patch_poll(monkeypatch, status_fn, approve_fn, thread_text_fn):
    """Patch the real unsloth_client functions research.py polls. Stubs the
    thread/run creation calls too so no live API is touched.

    If an earlier test's stub_client fixture replaced unsloth_client in
    sys.modules with a bare stub, restore the real module and rebind
    research.uc to it before patching."""
    import importlib
    import unsloth_client as uc_mod
    import research as R
    # An earlier stub_client test may have left research.uc bound to a bare
    # stub even though sys.modules now holds the real module. Re-import
    # research fresh whenever its uc is not the real module.
    if not hasattr(R.uc, "research_status") or R.uc is not uc_mod:
        for name in ("unsloth_client", "research", "draft"):
            sys.modules.pop(name, None)
        import research as R
        import unsloth_client as uc_mod
    for target in (uc_mod, R.uc):
        monkeypatch.setattr(target, "research_status", status_fn)
        monkeypatch.setattr(target, "research_approve", approve_fn)
        monkeypatch.setattr(target, "thread_text", thread_text_fn)
        monkeypatch.setattr(target, "ensure_thread",
                            lambda tid, title: (200, {}))
        monkeypatch.setattr(target, "add_message",
                            lambda tid, role, content: "mid-stub")
        monkeypatch.setattr(target, "research_run",
                            lambda q, ins, tid, mid, budgets=None:
                            (202, {"id": "run-stub"}))
    monkeypatch.setattr(R, "POLL_S", 0)
    return R


def test_truncated_report_is_recovered_from_thread(sandbox, monkeypatch):
    full_report = ('{"verdict": "story", "title": "T", "thesis": "th", '
                   '"findings": [{"claim": "c", "url": "https://x.example/1"}], '
                   '"picked": ["s"], "discarded": [], "connects": []}')
    truncated = ("> **Incomplete report.** Local model report reached its "
                 "output limit before completion.\n\n" + "x" * 200)

    calls = {"n": 0}

    def fake_status(run_id):
        calls["n"] += 1
        if calls["n"] == 1:
            return 200, {"status": "awaiting_approval", "planRevision": 1,
                         "planHash": "h"}
        return 200, {"status": "completed", "report": truncated,
                     "threadId": "ff-research-test", "id": "run1"}

    R = _patch_poll(monkeypatch, fake_status,
                    lambda rid, rev, h: (200, {}),
                    lambda tid: full_report)
    d = R.stage_research(["sig A"], {"items": [{"title": "sig A",
                                                "source": "s"}]})
    assert "Incomplete report" not in d["report"]
    assert d["report"] == full_report


def test_complete_report_is_left_alone(sandbox, monkeypatch):
    report = '{"verdict": "none", "reason": "nothing connects"}'
    called = []
    R = _patch_poll(
        monkeypatch,
        lambda rid: (200, {"status": "completed", "report": report,
                           "threadId": "t", "id": "r"}),
        lambda rid, rev, h: (200, {}),
        lambda tid: called.append(tid) or "SHOULD NOT BE USED")
    d = R.stage_research(["sig A"], {"items": [{"title": "sig A",
                                                "source": "s"}]})
    assert d["report"] == report
    assert not called


def test_question_is_truncated_to_api_limit(monkeypatch):
    """The research-run API caps `question` at 2000 chars (422 beyond that).
    With a big pool the API field must be truncated whole-line with a marker,
    while the thread message keeps the FULL seed list."""
    R = _patch_poll(monkeypatch,
                    lambda rid: (200, {"status": "completed",
                                       "report": "{}", "threadId": "t",
                                       "id": "r"}),
                    lambda rid, rev, h: (200, {}),
                    lambda tid: "")
    # 60 fat seeds blow past the 2000-char cap
    items = [{"title": f"Seed headline number {i} with some extra length "
                       f"to push past the API limit {i}",
              "source": "Test Source"} for i in range(60)]
    cands = {"items": items}
    captured = {}

    real_run = R.uc.research_run
    def spy_run(question, instructions, tid, mid, budgets=None, **kw):
        captured["question"] = question
        return real_run(question, instructions, tid, mid, budgets=budgets,
                        **kw)
    monkeypatch.setattr(R.uc, "research_run", spy_run)
    monkeypatch.setattr(R.uc, "add_message",
                        lambda tid, role, content:
                        captured.update(message=content) or "mid-stub")

    R.stage_research([it["title"] for it in items], cands, tier="paid")

    assert len(captured["question"]) <= 2000
    assert "more seeds omitted" in captured["question"]
    # the thread message keeps every seed
    assert captured["message"].count("- Seed headline") == 60
