"""Shared fixtures: isolated DATA/DB/tmp dirs + stubbed unsloth_client."""
import json, pathlib, sys, types, tempfile, shutil
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    """Isolated data dir + fresh DB + events path, wired into db/stages."""
    import db, stages
    db.DB = tmp_path / "pipeline.db"
    con = db.connect()
    (tmp_path / "story-ledger.json").write_text(json.dumps({"stories": []}))
    ev = stages.Cycle(tier="test", events_path=tmp_path / "events.jsonl")
    yield {"tmp": tmp_path, "con": con, "db": db, "events": ev.events_path}
    con.close()


@pytest.fixture
def stub_client(monkeypatch):
    """Install a programmable unsloth_client stub.

    Set stub.responses: list of (matcher, reply) — first matcher whose
    substring appears in the user prompt wins; a reply that is a LIST is
    consumed in order across matching calls. Records every call.

    Also purges any cached pipeline modules so a module-level
    `import unsloth_client as uc` re-binds to THIS stub (research.py and
    draft.py import it at module load)."""
    for mod in ("research", "draft", "unsloth_client"):
        sys.modules.pop(mod, None)
    uc = types.ModuleType("unsloth_client")
    uc.calls = []
    uc.responses = []

    def chat(system, user, max_tokens=8192, temperature=0.4):
        uc.calls.append({"system": system, "user": user})
        for matcher, reply in uc.responses:
            if matcher in user:
                # a list of replies is consumed in order (last repeats)
                if isinstance(reply, list):
                    i = sum(1 for c in uc.calls
                            if matcher in c["user"]) - 1
                    return reply[min(i, len(reply) - 1)]
                return reply
        raise AssertionError(f"no stub response matched; prompt head: {user[:120]}")
    uc.chat = chat
    uc.PERSONA_SCOUT = "scout"
    uc.PERSONA_CORRELATOR = "correlator"
    uc.PERSONA_EDITOR = "editor"
    uc.PERSONA_WRITER = "writer"
    uc.PERSONA_CORRELATIONS_WRITER = "corr-writer"
    uc.persona_description = lambda n: n
    monkeypatch.setitem(sys.modules, "unsloth_client", uc)
    return uc
