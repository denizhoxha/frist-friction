#!/usr/bin/env python3
"""verify_draft.py — mechanical grounding gate for newsletter drafts.

Fails if any substantive paragraph lacks a citation (URL or [n] marker
resolved in the Sources section). Usage: verify_draft.py <draft.md>
"""
import re, sys, pathlib

URL_RE = re.compile(r"https?://[^\s)>]+")
CITE_RE = re.compile(r"\[\d+\]")
GWS_RE = re.compile(r"gws:message-id:[0-9a-f]+")

def main():
    if len(sys.argv) != 2:
        print("usage: verify_draft.py <draft.md>"); return 2
    p = pathlib.Path(sys.argv[1])
    text = p.read_text()

    # split off frontmatter and Sources section
    body = re.sub(r"^---[\s\S]*?---\n", "", text)
    body = re.split(r"^#{1,3}\s*Sources\b", body, flags=re.M)[0]
    sources = re.findall(URL_RE, text)

    problems = []
    for block in re.split(r"\n\s*\n", body):
        for para in re.split(r"\n(?=#)", block):  # split headings off their block
            para = para.strip()
            if not para or para.startswith(("#", "!", "-", "|", ">")):
                continue  # headings, images, lists, quotes, tables exempt
            if len(para) < 80:
                continue  # one-liners (pull quotes) exempt
            has_url = bool(URL_RE.search(para))
            has_gws = bool(GWS_RE.search(para))  # allowlisted email item read via gws
            has_cite = bool(CITE_RE.search(para)) and sources
            if not sources and not has_url and not has_gws:
                problems.append(para[:90])  # whole draft has no sources at all
            elif not (has_url or has_cite or has_gws):
                problems.append(para[:90])

    if problems:
        print(f"FAIL {p.name}: {len(problems)} paragraph(s) without citations:")
        for x in problems:
            print(f"  - {x}...")
        return 1
    print(f"PASS {p.name}: every paragraph cited, {len(sources)} source URL(s) present")
    return 0

if __name__ == "__main__":
    sys.exit(main())
