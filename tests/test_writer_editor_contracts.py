"""Regression tests for Writer evidence and Editor failure semantics."""
import json
import pathlib
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))


def test_writer_brief_marks_missing_excerpt_and_limits():
    import draft
    brief = draft.build_writer_input(
        {"title": "Example", "thesis": "A thesis",
         "sources": [{"url": "https://example.com/a", "title": "Primary source",
                      "snippet": "The source states the measured result."}]},
        [{"claim": "Measured result", "url": "https://example.com/a",
          "supports": "The measured result only",
          "limitations": "Does not establish causation"},
         {"claim": "Unexcerpted claim", "url": "https://example.com/b"}])
    assert "SOURCE EXCERPT: The source states the measured result." in brief
    assert "WHAT IT SUPPORTS: The measured result only" in brief
    assert "LIMITS / NOT ESTABLISHED: Does not establish causation" in brief
    assert "(no excerpt supplied in research artifact)" in brief


def test_editor_schema_rejects_unparseable_response(stub_client):
    import research
    stub_client.responses = [("Judge this dispatch", "not JSON")]
    with pytest.raises(ValueError, match="not parseable JSON"):
        research.stage_judge("# A draft", {}, {"stories": []})


def test_editor_schema_rejects_score_axis_mismatch(stub_client):
    import research
    payload = {"score": 14, "verdict": "publish", "reason": "ok",
               "axis_scores": {k: 1 for k in
                   ("news", "correlation", "value", "freshness",
                    "prose", "claims", "clarity")},
               "title": "A title", "fixes": [], "notes": ""}
    stub_client.responses = [("Judge this dispatch", json.dumps(payload))]
    with pytest.raises(ValueError, match="does not equal"):
        research.stage_judge("# A draft", {}, {"stories": []})


def test_editor_transport_error_is_not_an_editorial_reject(
        sandbox, stub_client, monkeypatch):
    import draft
    monkeypatch.setattr(draft, "DATA", sandbox["tmp"])
    fake_research = types.SimpleNamespace(
        stage_judge=lambda *a, **k: (_ for _ in ()).throw(TimeoutError("timeout")))
    monkeypatch.setitem(sys.modules, "research", fake_research)
    result = draft.judge_dispatch("# A draft", {}, tier="free", attempts=2)
    assert result["_status"] == "error"
    assert "timeout" in result["error"]
    events = (sandbox["tmp"] / "draft-events.jsonl").read_text()
    assert events.count('"event": "editor_error"') == 2
