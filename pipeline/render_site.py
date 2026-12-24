#!/usr/bin/env python3
"""render_site.py — build dispatch pages from published markdown.

Reads content/published/*.md (grounding-gated drafts that passed the gate),
renders each to
dispatches/NNN-slug.html using the shared brand stylesheet
(site/design/brand.css). Run after verify_draft.py passes.

Usage: python3 pipeline/render_site.py
"""
import pathlib, re, html as H

ROOT = pathlib.Path(__file__).resolve().parent.parent
REVIEW = ROOT / "content" / "published"
OUT = ROOT / "dispatches"

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — first friction</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="../design/brand.css">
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
    tier_badge = "correlations" if meta.get("tier") == "paid" else "signals · free"
    body = f'<p><span class="badge">dispatch #{num.zfill(3)} · {tier_badge}</span></p>\n' + body
    page = PAGE.format(title=H.escape(title), desc=H.escape(title), body=body)
    out_path = OUT / (md_path.stem.split("-", 1)[0] + "-" +
                      md_path.stem.split("-", 2)[-1] + ".html")
    out_path.write_text(page)
    return out_path

def meta_of(md_path):
    text = md_path.read_text()
    meta = {}
    m = re.match(r"^---\n([\s\S]*?)\n---\n", text)
    body = text[m.end():] if m else text
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    # title = first # heading; summary = first non-quote, non-heading paragraph
    title, summary = "", ""
    for ln in body.split("\n"):
        if ln.startswith("# ") and not title:
            # strip "Dispatch #NNN — Signals: " prefix
            title = re.sub(r"^Dispatch #\d+ — \w+: ", "", ln[2:].strip())
        elif (ln.strip() and not ln.startswith(("#", ">", "---"))
              and not summary):
            summary = re.sub(r"\*\*|\`", "", ln)
            summary = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", summary)
            summary = re.sub(r"\(https?://[^)]+\)", "", summary)
    return meta, title, summary[:160]

def out_name(md_path):
    return md_path.stem.split("-", 1)[0] + "-" + md_path.stem.split("-", 2)[-1] + ".html"

def regenerate_lists(published):
    """Rewrite the dispatch grid in index.html and the rows in archive.html
    from content/published/*.md, newest first. Blocks between stable markers
    are replaced; the rest of both pages is untouched."""
    import datetime
    rows = []
    for md in sorted(published, key=lambda m: m.stat().st_mtime, reverse=True):
        meta, title, summary = meta_of(md)
        if not title:
            continue
        href = "dispatches/" + out_name(md)
        theme = meta.get("theme", "signals")
        tier = "correlations" if meta.get("tier") == "paid" else "signals · free"
        date = meta.get("generated", datetime.date.today().isoformat())
        n_cites = len(set(re.findall(r'https?://[^\s)\]]+', md.read_text())))
        rows.append((href, title, summary, theme, tier, date, n_cites))

    # index.html: cards
    idx_path = ROOT / "index.html"
    if idx_path.exists():
        idx = idx_path.read_text()
        cards = "\n".join(
            f'''      <a class="card" href="{h}">
        <span class="badge tag">{th}</span>
        <h3>{H.escape(ti)}</h3>
        <p>{H.escape(s)}</p>
        <span class="cite">{n} sources →</span>
      </a>''' for h, ti, s, th, _t, _d, n in rows)
        new = re.sub(r'(<div class="grid">)[\s\S]*?(\n    </div>)',
                     lambda m: m.group(1) + "\n" + cards + m.group(2), idx, count=1)
        if new != idx:
            idx_path.write_text(new)
            print("regenerated index.html")

    # archive.html: rows
    arch_path = ROOT / "archive.html"
    if arch_path.exists():
        arch = arch_path.read_text()
        arows = "\n".join(
            f'''    <div class="row">
      <span class="date">{d}</span>
      <div>
        <h2><a href="{h}">{H.escape(ti)}</a></h2>
        <p>{H.escape(s)}</p>
      </div>
      <span class="tier{" paid" if "correlations" in t2 else ""}">{t2}</span>
    </div>''' for h, ti, s, _th, t2, d, _n in rows)
        new = re.sub(r'(<div class="list">)[\s\S]*?(\n  </div>)',
                     lambda m: m.group(1) + "\n" + arows + m.group(2), arch, count=1)
        if new != arch:
            arch_path.write_text(new)
            print("regenerated archive.html")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    published = sorted(REVIEW.glob("*.md"))
    for md in published:
        p = render(md)
        print("rendered", p.relative_to(ROOT))
    regenerate_lists(published)

if __name__ == "__main__":
    main()
