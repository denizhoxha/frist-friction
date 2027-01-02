"""Tests for the draft.py judge->revise->archive->continue loop."""
import json, pathlib, sys
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))

DRAFT = """# Test story headline

Facts paragraph one cites the DRAM shortage with a citation [1] about prices
rising sharply on datacenter demand across the next two years.

> Judgment: the title is the substance of this correlation.

## Sources

1. https://example.com/one
"""

REVISED = DRAFT.replace("rising sharply", "rising sharply per J.P. Morgan")
# a second, distinct writer draw for the two-shot path (point-4)
DRAFT_B = DRAFT.replace("rising sharply", "climbing steeply")

RESEARCH = {"verdict": "story", "kind": "new", "title": "Test story headline",
            "thesis": "t", "picked": ["sig A"],
            "findings": [{"claim": "c", "url": "https://example.com/one"}]}


def judge_json(score, verdict, reason="r", fixes=None, title=None):
    score = min(14, score)
    remaining = score
    axes = {}
    for axis in ("news", "correlation", "value", "freshness",
                 "prose", "claims", "clarity"):
        axes[axis] = min(2, remaining)
        remaining -= axes[axis]
    verdict = "publish" if score >= 12 else "reject"
    return json.dumps({"score": score, "verdict": verdict, "reason": reason,
                       "axis_scores": axes, "fixes": fixes or [],
                       "title": title})


@pytest.fixture
def draft_mod(sandbox, stub_client, monkeypatch):
    import draft as D
    monkeypatch.setattr(D, "DATA", sandbox["tmp"])
    (sandbox["tmp"] / "drafts").mkdir(parents=True, exist_ok=True)
    (sandbox["tmp"] / "rejected").mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(D, "DRAFTS", sandbox["tmp"] / "drafts")
    monkeypatch.setattr(D, "REJECTED", sandbox["tmp"] / "rejected")
    monkeypatch.setattr(D.db, "connect", lambda: sandbox["con"])
    return D


def write_verdict(tmp, research=RESEARCH, name="r.json"):
    p = tmp / name
    p.write_text(json.dumps(research))
    return str(p)


def test_reject_then_revise_then_publish(sandbox, stub_client, draft_mod, monkeypatch):
    # matcher order = specificity: revise > judge > the two writer draws.
    # two-shot (point-4) asks the writer twice; the list is consumed in order,
    # so draw 1 -> DRAFT, draw 2 -> DRAFT_B. Both draws are judged weak, so
    # DRAFT (higher-of-a-tie, first) becomes the pre-judged winner and the
    # downstream loop revises it (J.P. Morgan) and publishes.
    stub_client.responses = [
        ("YOUR DRAFT (revise it)", REVISED),
        ("Judge this dispatch", [
            # two-shot: both draws rejected -> neither publishes here
            judge_json(11, "reject", "draw one weak", ["Fix the X"]),
            judge_json(11, "reject", "draw two weak", ["Fix the Y"]),
            # downstream round 2 of the same text: still weak
            judge_json(12, "reject", "weak claims", ["Fix the X", "Fix the Y"]),
            # round 3: the revision landed
            judge_json(15, "publish", "good", title="Test story headline")]),
        ("FINDINGS:", [DRAFT, DRAFT_B]),
    ]
    monkeypatch.setattr(sys, "argv",
                        ["draft.py", "--verdict", write_verdict(sandbox["tmp"])])
    draft_mod.main()
    drafts = list((sandbox["tmp"] / "drafts").glob("*.md"))
    assert len(drafts) == 1
    text = drafts[0].read_text()
    assert "J.P. Morgan" in text   # the revision landed on the winning draw
    assert "climbing steeply" not in text   # draw 2 lost the tie


def test_reject_budget_exhausted_archives_to_rejected(sandbox, stub_client,
                                                      draft_mod, monkeypatch):
    stub_client.responses = [
        ("YOUR DRAFT (revise it)", DRAFT),   # revision doesn't fix it
        ("Judge this dispatch", [
            judge_json(11, "reject", "still bad", ["Fix Z"]),
            judge_json(11, "reject", "still bad again", ["Fix Z"])]),
        ("FINDINGS:", DRAFT),
    ]
    monkeypatch.setattr(sys, "argv",
                        ["draft.py", "--verdict", write_verdict(sandbox["tmp"])])
    draft_mod.main()
    rej = list((sandbox["tmp"] / "rejected").glob("*.md"))
    assert len(rej) == 1
    assert not list((sandbox["tmp"] / "drafts").glob("*.md"))  # never trashed silently
    rows = sandbox["db"].recent_rejects(sandbox["con"])
    assert len(rows) == 1
    assert rows[0]["draft_path"] == str(rej[0])
    assert rows[0]["fixes"] == ["Fix Z"]
    verdict = json.loads((sandbox["tmp"] / "research-latest.json").read_text())
    assert verdict["verdict"] == "none"


def test_continue_from_saved_rejected_draft(sandbox, stub_client, draft_mod,
                                            monkeypatch):
    # seed a recorded reject whose saved draft matches the verdict title
    import draft as D
    rej_dir = sandbox["tmp"] / "rejected"
    rej_dir.mkdir(exist_ok=True)
    saved = rej_dir / "001-test-story-headline.md"
    saved.write_text(DRAFT)
    sandbox["db"].add_rejected_story(
        sandbox["con"], title="Test story headline", tier="free", score=11,
        reason="old", fixes=["Fix Z"], draft_path=str(saved), signals=["sig A"])
    stub_client.responses = [
        ("Judge this dispatch", judge_json(15, "publish", "good now")),
    ]
    monkeypatch.setattr(sys, "argv",
                        ["draft.py", "--verdict", write_verdict(sandbox["tmp"])])
    draft_mod.main()
    drafts = list((sandbox["tmp"] / "drafts").glob("*.md"))
    assert len(drafts) == 1
    # zero writer calls: the saved draft was reused, not re-rolled
    assert not any("FINDINGS:" in c["user"] for c in stub_client.calls)


def test_writer_input_carries_reject_constraints(sandbox, stub_client,
                                                 draft_mod, monkeypatch):
    import draft as D
    sandbox["db"].add_rejected_story(
        sandbox["con"], title="Amazon opens the catalog", tier="free",
        score=13, reason="negative-existence claims",
        fixes=["drop the MCP paragraph"])
    stub_client.responses = [
        ("Judge this dispatch", judge_json(15, "publish", "ok")),
        ("FINDINGS:", DRAFT),
    ]
    monkeypatch.setattr(sys, "argv",
                        ["draft.py", "--verdict", write_verdict(sandbox["tmp"])])
    draft_mod.main()
    write_calls = [c for c in stub_client.calls if "FINDINGS:" in c["user"]]
    assert write_calls
    assert "RECENT EDITOR REJECTS" in write_calls[0]["user"]
    assert "drop the MCP paragraph" in write_calls[0]["user"]


def test_no_story_verdict_is_quiet_noop(sandbox, stub_client, draft_mod,
                                        monkeypatch):
    monkeypatch.setattr(sys, "argv", ["draft.py", "--verdict",
                        write_verdict(sandbox["tmp"],
                                      {"verdict": "none", "reason": "quiet"})])
    draft_mod.main()
    assert not stub_client.calls
    assert not list((sandbox["tmp"] / "drafts").glob("*.md"))


def test_same_story_matching():
    import draft as D
    assert D._same_story(
        "The Memory Turn: a DRAM price forecast and an export-control rule",
        "The Memory Turn: how an export-control rule became a DRAM event")
    assert not D._same_story(
        "The Memory Turn: DRAM and export controls",
        "Amazon opens the catalog: agentic commerce at the checkout")


def test_writer_preamble_is_recovered(sandbox, stub_client, draft_mod,
                                      monkeypatch):
    """The model sometimes prefaces the dispatch with prose; the H1 must be
    recovered rather than the whole reply discarded."""
    stub_client.responses = [
        ("Judge this dispatch", judge_json(15, "publish", "ok")),
        ("FINDINGS:", "Here is the dispatch you requested:\n\n" + DRAFT),
    ]
    monkeypatch.setattr(sys, "argv",
                        ["draft.py", "--verdict", write_verdict(sandbox["tmp"])])
    draft_mod.main()
    drafts = list((sandbox["tmp"] / "drafts").glob("*.md"))
    assert len(drafts) == 1
    assert drafts[0].read_text().startswith("---")


def test_writer_malformed_is_retried(sandbox, stub_client, draft_mod,
                                     monkeypatch):
    """First reply garbage, second good: the retry must save the cycle."""
    stub_client.responses = [
        ("Judge this dispatch", judge_json(15, "publish", "ok")),
        ("FINDINGS:", [
            "I cannot write that dispatch.",          # attempt 1: no H1
            DRAFT,                                     # attempt 2: good
        ]),
    ]
    monkeypatch.setattr(sys, "argv",
                        ["draft.py", "--verdict", write_verdict(sandbox["tmp"])])
    draft_mod.main()
    drafts = list((sandbox["tmp"] / "drafts").glob("*.md"))
    assert len(drafts) == 1


def test_writer_both_attempts_malformed_publishes_nothing(sandbox,
                                                          stub_client,
                                                          draft_mod,
                                                          monkeypatch):
    stub_client.responses = [
        ("FINDINGS:", ["no heading here at all", "still no heading"]),
    ]
    monkeypatch.setattr(sys, "argv",
                        ["draft.py", "--verdict", write_verdict(sandbox["tmp"])])
    draft_mod.main()
    assert not list((sandbox["tmp"] / "drafts").glob("*.md"))
    assert not list((sandbox["tmp"] / "rejected").glob("*.md"))


# --- truncation continuation (fresh-session completion of a cut-off draft) ---

TRUNC_DRAFT = """# Test story headline

Facts paragraph one cites the DRAM shortage with a citation [1] about prices
rising sharply on datacenter demand across the next two years and the market
has clearly turned and nobody seems to be prepared for what comes

## Sources

1. https://example.com/one
"""

CONTINUATION = """rising sharply on datacenter demand across the next two years. The
shortage touches every layer of the stack, from HBM packaging to the power
grid itself.

> Judgment: the title is the substance of this correlation.

## Sources

1. https://example.com/one
"""


def test_truncated_draw_is_completed_by_continuation(sandbox, stub_client,
                                                     draft_mod, monkeypatch):
    """A writer draw that stops mid-sentence is completed by a fresh
    continuation call before the editor ever sees it."""
    stub_client.responses = [
        # the continuation prompt contains "cut off mid-sentence"
        ("cut off mid-sentence", CONTINUATION),
        ("Judge this dispatch", judge_json(15, "publish", "ok")),
        ("FINDINGS:", [TRUNC_DRAFT, DRAFT]),
    ]
    monkeypatch.setattr(sys, "argv",
                        ["draft.py", "--verdict", write_verdict(sandbox["tmp"])])
    draft_mod.main()
    drafts = list((sandbox["tmp"] / "drafts").glob("*.md"))
    assert len(drafts) == 1
    text = drafts[0].read_text()
    # the completed text ends properly, not mid-sentence
    assert not text.rstrip().endswith("comes")
    # and a continuation call actually happened
    assert any("cut off mid-sentence" in c["user"] for c in stub_client.calls)


def test_is_truncated_helper():
    import draft as D
    assert D._is_truncated(TRUNC_DRAFT) is True
    assert D._is_truncated(DRAFT) is False
    # a heading-only body is not "truncated"
    assert D._is_truncated("# Just a title\n") is False


def test_same_story_event_cluster_matching():
    """The five DeepMind cryptanalysis dispatches had five different titles;
    word-overlap alone missed them. Event-cluster matching must catch the
    reworded retellings — and must NOT collide unrelated 'memory' stories."""
    import draft as D
    # same event, reworded, different vendor brand (DeepMind vs Google)
    assert D._same_story(
        "DeepMind made \"don't help break encryption\" a model-level rule. "
        "The carve-out list is the product.",
        "Google makes cryptanalysis a prohibited use — and begins rolling "
        "out model-level guardrails in the same post")
    assert D._same_story(
        "DeepMind ships a named guardrail against using Gemini to break "
        "widely used encryption",
        "Google makes cryptanalysis a prohibited use")
    # unrelated stories that merely share the word 'memory'
    assert not D._same_story(
        "The Memory Turn: a DRAM price forecast and an export-control rule",
        "Memory inflates, capability deflates — and only one of the two "
        "can be shipped")


def test_duplicate_guard_blocks_new_verdict(sandbox, draft_mod, monkeypatch):
    """A NEW verdict for a story already in the ledger is skipped. A CONTINUE
    is NO LONGER auto-exempt: duplicate_of() now flags the match regardless of
    kind, and the caller (main) decides via _has_real_delta + CONTINUE_MAX."""
    import draft as D
    ledger = {"stories": [
        {"dispatch": 7, "title": "Google makes cryptanalysis a prohibited "
         "use — and begins rolling out model-level guardrails in the same "
         "post", "kind": "new"}]}
    dup = D.duplicate_of(ledger, "DeepMind made \"don't help break "
                                 "encryption\" a model-level rule.", "new")
    assert dup is not None and dup["dispatch"] == 7
    # CONTINUE is no longer exempt at the duplicate_of level — the match is
    # returned so main() can apply the delta + cap checks.
    assert D.duplicate_of(ledger, "DeepMind made \"don't help break "
                                  "encryption\" a model-level rule.",
                          "continue") is not None


def test_continue_requires_real_delta(sandbox, draft_mod):
    """_has_real_delta: a CONTINUE must name what changed. Empty, tiny, or
    'nothing new' placeholders are not deltas."""
    import draft as D
    assert D._has_real_delta({"delta": ""}) is False
    assert D._has_real_delta({"delta": "same"}) is False
    assert D._has_real_delta({"delta": "no new information available"}) is False
    assert D._has_real_delta(
        {"delta": "DeepMind published an explicit admission that its "
                  "guardrails produce unnecessary refusals for defensive "
                  "cryptanalysis work."}) is True


def test_continue_cap_counts_prior_covering_dispatches(sandbox, draft_mod):
    """continue_count counts every published dispatch covering the same event,
    so main() can refuse a CONTINUE beyond CONTINUE_MAX."""
    import draft as D
    ledger = {"stories": [
        {"dispatch": 7, "title": "Google makes cryptanalysis a prohibited "
         "use — and begins rolling out model-level guardrails", "kind": "new"},
        {"dispatch": 9, "title": "DeepMind made \"don't help break "
         "encryption\" a model-level rule", "kind": "continue"},
        {"dispatch": 10, "title": "DeepMind ships a named guardrail against "
         "using Gemini to break widely used encryption", "kind": "continue"}]}
    n = D.continue_count(ledger, "The 22 days between a lab finding a crypto "
                                 "weakness in-house and shipping a guardrail")
    assert n == 3
    assert n > D.CONTINUE_MAX  # so a further CONTINUE would be refused


def test_recover_findings_from_sources(sandbox, draft_mod):
    """When the verdict JSON loses its findings but the run fetched sources,
    _recover_findings rebuilds grounded findings from those sources."""
    import draft as D
    research = {"findings": [], "sources": [
        {"url": "https://deepmind.google/blog/x", "title": "Safeguards post",
         "snippet": "..."},
        {"url": "https://example.com/y", "title": "", "snippet": "short"},
        {"url": "", "title": "no url", "snippet": "skip me"}]}
    rec = D._recover_findings(research)
    assert len(rec) == 2
    assert rec[0] == {"claim": "Safeguards post",
                      "url": "https://deepmind.google/blog/x"}
    assert rec[1]["url"] == "https://example.com/y"
