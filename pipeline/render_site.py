#!/usr/bin/env python3
"""render_site.py — build dispatch pages from reviewed markdown drafts.

Reads content/review/*.md (grounding-gated drafts), renders each to
site/app/dispatches/NNN-slug.html using the shared brand stylesheet
(site/design/brand.css). Run after verify_draft.py passes.

Usage: python3 pipeline/render_site.py
"""
import pathlib, re, html as H

ROOT = pathlib.Path(__file__).resolve().parent.parent
REVIEW = ROOT / "content" / "review"
OUT = ROOT / "site" / "app" / "dispatches"

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — first friction</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="../../design/brand.css">
</head>
<body>
<div class="wrap">
  <nav aria-label="Main">
    <a class="brand" href="../index.html">first<span class="dot">·</span>friction</a>
    <div class="links"><a href="../index.html#signals">Signals</a><a href="../archive.html">Archive</a><a href="../index.html#rule">The rule</a><a href="../index.html#plans">Plans</a></div>
  </nav>
</div>
<article class="dispatch">
{body}
</article>
<footer>
  <div class="wrap">
    <span>firstfriction.com · grounded sources only</span>
    <span><a href="../archive.html">archive</a> · <a href="../index.html">home</a></span>
  </div>
</footer>
</body>
</html>
"""

def inline(s):
    s = H.escape(s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^\s)]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s

def render(md_path):
    text = md_path.read_text()
    meta = {}
    m = re.match(r"^---\n([\s\S]*?)\n---\n", text)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        text = text[m.end():]

    out = []
    for ln in text.split("\n"):
        if ln.startswith("> "):
            out.append(f"<blockquote>{inline(ln[2:])}</blockquote>")
        elif ln.startswith("## "):
            out.append(f"<h2>{inline(ln[3:])}</h2>")
        elif ln.startswith("# "):
            out.append(f"<h1>{inline(ln[2:])}</h1>")
        elif ln.strip() == "---":
            out.append("<hr>")
        elif ln.strip():
            out.append(f"<p>{inline(ln)}</p>")

    title = meta.get("dispatch", md_path.stem)
    body = "\n".join(out)
    # dispatch header: number badge (+ paid preview banner until payments exist)
    num = md_path.stem.split("-")[0]
    tier_badge = "correlations · paid preview" if meta.get("tier") == "paid" else "signals · free"
    body = f'<p><span class="badge">dispatch #{num.zfill(3)} · {tier_badge}</span></p>\n' + body
    page = PAGE.format(title=H.escape(title), desc=H.escape(title), body=body)
    out_path = OUT / (md_path.stem.split("-", 1)[0] + "-" +
                      md_path.stem.split("-", 2)[-1] + ".html")
    out_path.write_text(page)
    return out_path

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for md in sorted(REVIEW.glob("*.md")):
        p = render(md)
        print("rendered", p.relative_to(ROOT))

if __name__ == "__main__":
    main()
