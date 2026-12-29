"""Tests for the verify_draft.py grounding linter."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "pipeline"))
import verify_draft as V

GOOD = """---
dispatch: friction 001
tier: free
---
# Story headline

DRAM prices will rise 400% by 2026 on AI datacenter demand, per J.P. Morgan
Global Research, which models the shortage against hyperscaler buildouts [1].

> Judgment: the title is the substance. Weights are copyable; a datacenter
> seat is not.

## Sources

1. https://example.com/jpmorgan-dram
"""


def run(tmp_path, text):
    p = tmp_path / "d.md"
    p.write_text(text)
    old = sys.argv
    sys.argv = ["verify_draft.py", str(p)]
    try:
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = V.main()
        return rc, buf.getvalue()
    finally:
        sys.argv = old


def test_clean_draft_passes(tmp_path):
    rc, out = run(tmp_path, GOOD)
    assert rc == 0
    assert "PASS" in out


def test_uncited_fact_paragraph_fails_with_fix_message(tmp_path):
    bad = GOOD.replace(
        "per J.P. Morgan\nGlobal Research, which models the shortage against "
        "hyperscaler buildouts [1].",
        "the market has clearly turned and everyone knows prices will spike "
        "because supply chains cannot respond quickly enough this quarter.")
    rc, out = run(tmp_path, bad)
    assert rc == 1
    assert "[cite]" in out
    assert "FIX:" in out


def test_uncited_judgment_blockquote_is_exempt(tmp_path):
    # the > Judgment: form never fails, even with no citation
    assert run(tmp_path, GOOD)[0] == 0


def test_dead_cite_reported(tmp_path):
    bad = GOOD.replace("[1].", "[99].")
    rc, out = run(tmp_path, bad)
    assert rc == 1
    assert "[dead-cite]" in out
    assert "[99]" in out


def test_orphan_source_reported(tmp_path):
    bad = GOOD.replace("[1].", ".").replace("per J.P. Morgan", "Analysts say")
    # remove the citation but keep the source listed
    rc, out = run(tmp_path, bad)
    assert rc == 1
    assert "[orphan-src]" in out


def test_duplicate_sources_heading_reported(tmp_path):
    bad = GOOD.replace("## Sources", "## Sources\n\n## Sources")
    rc, out = run(tmp_path, bad)
    assert rc == 1
    assert "[duplicate]" in out


def test_missing_sources_section_reported(tmp_path):
    bad = GOOD.split("## Sources")[0]
    rc, out = run(tmp_path, bad)
    assert rc == 1
    assert "[source-list]" in out


def test_plain_judgment_marker_passes(tmp_path):
    # 'Judgment: ...' as a plain (non-blockquoted) paragraph is accepted
    text = GOOD.replace("> Judgment: the title is the substance. Weights are "
                        "copyable; a datacenter\n> seat is not.",
                        "Judgment: the title is the substance. Weights are "
                        "copyable; a datacenter seat is not, and that is the "
                        "whole point of reading the two stories together.")
    rc, out = run(tmp_path, text)
    assert rc == 0, out


def test_failure_message_forbids_gaming(tmp_path):
    bad = GOOD.replace("[1].", "[99].")
    rc, out = run(tmp_path, bad)
    assert "Do not delete rules or citations" in out


def test_render_strips_judgment_label():
    """The markdown keeps 'Judgment:' (the grounding gate needs it) but the
    rendered page must not show the literal label — the blockquote styling
    carries the signal (Deniz, Dec 2026)."""
    import re
    import render_site as RS
    src = pathlib.Path(RS.__file__).read_text()
    # the renderer must strip the label before emitting the blockquote
    assert "Judgment(?:, not sourced fact)?" in src
    assert "<blockquote>{inline(body_ln)}</blockquote>" in src
    # the strip regex itself:
    strip = re.compile(r"^Judgment(?:, not sourced fact)?\s*[:\u2014]\s*")
    assert strip.sub("", "Judgment: the title is the substance.") == \
        "the title is the substance."
    assert strip.sub("", "Judgment, not sourced fact: an inference.") == \
        "an inference."
    assert strip.sub("", "A normal quote stays untouched.") == \
        "A normal quote stays untouched."


LEAD_CITE_BAD = """---
dispatch: friction 001
tier: free
---
# Story headline

Anthropic announced a new usage policy update on October 8, per the AlphaSignal
newsletter which covered the change extensively across its December issue [1].

## Sources

1. https://alphasignal.ai/issue-42
"""

LAB_CITE_GOOD = """---
dispatch: friction 001
tier: free
---
# Story headline

Anthropic announced a new usage policy update on October 8, 2026, per its own
announcement page [1].

## Sources

1. https://www.anthropic.com/news/2026-usage-policy-update
"""


def test_blog_citation_for_lab_action_passes(tmp_path):
    """The receipts concept was removed: a lab-action paragraph citing a
    newsletter/blog domain is no longer a finding — blogs and domain experts
    are legitimate sources."""
    rc, out = run(tmp_path, LEAD_CITE_BAD)
    assert rc == 0
    assert "lead-cite" not in out


def test_lab_own_domain_citation_passes(tmp_path):
    rc, out = run(tmp_path, LAB_CITE_GOOD)
    assert rc == 0
    assert "lead-cite" not in out


TRUNCATED = """---
dispatch: friction 001
tier: free
---
# Story headline

A long paragraph of prose that runs on and on and just never quite reaches

## Sources

1. https://example.com/one [1]
"""


def test_truncated_draft_fails_with_fix_message(tmp_path):
    """The truncated rule: a draft whose last prose line has no terminal
    punctuation fails with a concrete completion instruction."""
    rc, out = run(tmp_path, TRUNCATED)
    assert rc == 1
    assert "truncated" in out
    assert "mid-sentence" in out
    assert "FIX:" in out


def test_complete_draft_is_not_flagged_truncated(tmp_path):
    rc, out = run(tmp_path, GOOD)
    assert rc == 0
    assert "truncated" not in out
