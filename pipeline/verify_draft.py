#!/usr/bin/env python3
"""verify_draft.py — the grounding linter for newsletter drafts.

A bundle of named rules, each emitting a human-readable finding with the
line number, the offending excerpt, and a concrete instruction on how to fix
it — so the LLM (or Deniz) knows exactly what to repair, not just that the
draft failed. Exit 0 = every rule clean.

Rules:
  cite          every substantive paragraph carries a citation (URL, [n]
                resolved in Sources, gws item), or is labeled Judgment
  judgment      interpretation is labeled: blockquote or 'Judgment:' marker
  dead-cite     every [n] in the body resolves in the Sources list
  orphan-src    every numbered source is cited at least once in the body
  source-list   Sources section exists with numbered entries
  duplicate     no repeated Sources heading (writer artifact)
  truncated     the draft ends mid-sentence (writer hit its token budget);
                it must be completed before the editor ever sees it

Usage: verify_draft.py <draft.md>
"""
import re, sys, pathlib

URL_RE = re.compile(r"https?://[^\s)>]+")
CITE_RE = re.compile(r"\[(\d+)\]")
GWS_RE = re.compile(r"gws:message-id:[0-9a-f]+")
# a paragraph is 'substantive' when it is prose: not heading/image/list/table/
# quote, and at least 80 chars
JUDGE_MARK_RE = re.compile(
    r"^\**\s*Judgment\b[^\n]{0,60}?\**\s*[:\u2014\-]", re.M | re.I)



def excerpt(para, width=100):
    """One-line human-readable excerpt of a paragraph."""
    s = re.sub(r"\s+", " ", para.strip())
    return s[:width] + ("\u2026" if len(s) > width else "")


def line_of(text, para):
    """1-based line number where para (or marker) starts in text."""
    head = para.strip()[:30]
    if not head:
        return 0
    for i, ln in enumerate(text.splitlines(), 1):
        if head in ln:
            return i
    return 0


def check(body, sources_block, all_text):
    """Run every rule. Returns list of (rule, message) findings."""
    findings = []
    src_nums = set()
    for m in re.finditer(r"^\s*(\d+)\.\s", sources_block, flags=re.M):
        src_nums.add(int(m.group(1)))

    # --- cite: substantive paragraphs must carry a citation or a Judgment mark
    for block in re.split(r"\n\s*\n", body):
        for para in re.split(r"\n(?=#)", block):
            para = para.strip()
            if not para or para.startswith(("#", "!", "-", "|", ">")):
                continue
            if len(para) < 80:
                continue
            ln = line_of(all_text, para)
            has_url = bool(URL_RE.search(para))
            has_gws = bool(GWS_RE.search(para))
            cites = [int(n) for n in CITE_RE.findall(para)]
            has_cite = bool(cites) and all(n in src_nums for n in cites) \
                if src_nums else bool(cites)
            if JUDGE_MARK_RE.search(para):
                continue  # labeled judgment: interpretation, not a fact claim
            if not (has_url or has_cite or has_gws):
                # interpretive-shaped prose gets the judgment-rule message
                # instead of a duplicate cite finding
                interp = bool(re.search(
                    r"\b(is|are|means?|becomes?|the (point|question|constraint|"
                    r"difference)|this (means|changes|shows)|not \w+ but)\b",
                    para, re.I))
                if interp:
                    continue  # reported once by the judgment rule below
                findings.append(("cite", (
                    f"line {ln}: paragraph states facts but carries no citation: "
                    f"\u201c{excerpt(para)}\u201d\n"
                    f"      FIX: attach the supporting source \u2014 an inline URL, a "
                    f"[n] marker matching the Sources list, or a gws:message-id.")))

    # --- judgment: uncited long paragraphs that READ like interpretation
    #     but carry no label -> tell the writer to label or source them
    for block in re.split(r"\n\s*\n", body):
        for para in re.split(r"\n(?=#)", block):
            para = para.strip()
            if not para or para.startswith(("#", "!", "-", "|", ">")):
                continue
            if len(para) < 80:
                continue
            if (URL_RE.search(para) or CITE_RE.search(para)
                    or GWS_RE.search(para) or JUDGE_MARK_RE.search(para)):
                continue
            # only prose that survived 'cite' but is interpretation-shaped
            if re.search(r"\b(is|are|means?|becomes?|the (point|question|constraint|difference)|"
                         r"this (means|changes|shows)|not \w+ but)\b", para, re.I):
                ln = line_of(all_text, para)
                findings.append(("judgment", (
                    f"line {ln}: uncited paragraph reads as interpretation: \u201c{excerpt(para)}\u201d\n"
                    f"      FIX: either cite the source it rests on, or label it as "
                    f"your take by starting the paragraph with \u201c> Judgment:\u201d or "
                    f"\u201cJudgment:\u201d. Unlabeled interpretation never passes.")))

    # --- dead-cite: [n] markers that resolve to nothing in Sources
    cited = set()
    body_wo_src = re.split(r"^#{1,3}\s*Sources\b", all_text, flags=re.M)[0]
    for m in re.finditer(r"\[(\d+)\]", body_wo_src):
        n = int(m.group(1))
        cited.add(n)
        if src_nums and n not in src_nums:
            ln = line_of(all_text, m.group(0))
            ctx = re.sub(r"\s+", " ", body_wo_src[max(0, m.start()-60):m.end()+20]).strip()
            findings.append(("dead-cite", (
                f"line {ln}: citation [{n}] does not exist in the Sources list "
                f"(Sources numbers {min(src_nums)}\u2013{max(src_nums)}) \u2014 context: \u201c\u2026{ctx}\u2026\u201d\n"
                f"      FIX: renumber [{n}] to the correct source, or add the "
                f"missing source as a numbered entry at the bottom.")))

    # --- orphan-src: numbered sources never cited in the body
    if src_nums and body_wo_src.strip():
        for n in sorted(src_nums - cited):
            findings.append(("orphan-src", (
                f"source {n} is listed but never cited in the text\n"
                f"      FIX: cite [{n}] where its claim appears, or delete the "
                f"unused entry from Sources.")))

    # --- truncated: the writer hit its token budget mid-sentence. A
    #     truncated draft must never reach the editor: it is completed by a
    #     fresh continuation call in draft.py before judging. Detection: the
    #     body's last non-empty line is prose that ends without terminal
    #     punctuation (not a heading, list item, source line, or blockquote).
    body_lines = [ln.strip() for ln in body.splitlines()
                  if ln.strip() and not ln.strip().startswith("#")]
    if body_lines:
        last = body_lines[-1]
        if (len(last) > 40 and not last.endswith((".", "!", "?", '"', "’"))
                and not last.startswith(("-", "|", ">", "1.", "*"))
                and not re.match(r"^\d+\.\s*https?://", last)):
            findings.append(("truncated", (
                f"the draft ends mid-sentence: \u201c{excerpt(last)}\u201d\n"
                f"      FIX: complete the final paragraph and land the piece "
                f"with its closing 'what it means / what to watch' paragraph. "
                f"Nothing truncated publishes.")))

    # --- source-list: Sources section missing or empty
    m = re.search(r"^#{1,3}\s*Sources\b.*$", all_text, flags=re.M)
    if not m:
        findings.append(("source-list", (
            "no '## Sources' section found\n"
            "      FIX: end the dispatch with a '## Sources' heading and a "
            "numbered list (1. URL) of every source cited in the text.")))
    else:
        block = all_text[m.end():]
        if len(re.findall(r"^\s*\d+\.\s", block, flags=re.M)) == 0:
            findings.append(("source-list", (
                "'## Sources' section exists but has no numbered entries\n"
                "      FIX: list every cited source as '1. URL' lines under it.")))

    # --- duplicate: repeated Sources heading (known writer artifact)
    n_src_heads = len(re.findall(r"^#{1,3}\s*Sources\b", all_text, flags=re.M))
    if n_src_heads > 1:
        findings.append(("duplicate", (
            f"'## Sources' heading appears {n_src_heads} times\n"
            "      FIX: keep exactly one Sources section at the end; delete the "
            "duplicate heading and merge its entries.")))

    return findings


def main():
    if len(sys.argv) != 2:
        print("usage: verify_draft.py <draft.md>"); return 2
    p = pathlib.Path(sys.argv[1])
    text = p.read_text()

    # split off frontmatter and Sources section
    stripped = re.sub(r"^---[\s\S]*?---\n", "", text)
    body = re.split(r"^#{1,3}\s*Sources\b", stripped, flags=re.M)[0]
    m = re.search(r"^#{1,3}\s*Sources\b.*$", stripped, flags=re.M)
    sources_block = stripped[m.end():] if m else ""

    findings = check(body, sources_block, text)

    if findings:
        by_rule = {}
        for rule, msg in findings:
            by_rule.setdefault(rule, []).append(msg)
        print(f"FAIL {p.name}: {len(findings)} finding(s) across "
              f"{len(by_rule)} rule(s) {sorted(by_rule)}:")
        for rule in sorted(by_rule):
            print(f"\n  [{rule}]")
            for msg in by_rule[rule]:
                print(f"  - {msg}")
        print("\nFix every finding above and re-run this linter before "
              "resubmitting the draft. Do not delete rules or citations "
              "to make the check pass.")
        return 1
    n_urls = len(re.findall(URL_RE, text))
    print(f"PASS {p.name}: all lint rules clean "
          f"({len(src_nums_of(text))} numbered source(s), {n_urls} URL(s))")
    return 0


def src_nums_of(text):
    m = re.search(r"^#{1,3}\s*Sources\b.*$", text, flags=re.M)
    if not m:
        return set()
    return {int(x) for x in re.findall(
        r"^\s*(\d+)\.\s", text[m.end():], flags=re.M)}

if __name__ == "__main__":
    sys.exit(main())
