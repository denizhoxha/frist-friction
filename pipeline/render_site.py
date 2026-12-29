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

# Shared chrome components — single source of truth lives in
# design/partials/nav.html and design/partials/footer.html. Edit those files,
# not this one. {{PREFIX}} is "" for root pages and "../" for dispatch pages.
PARTIALS = ROOT / "design" / "partials"

def _partial(name, prefix=""):
    s = (PARTIALS / name).read_text()
    # substitute the token in markup only; leave any header comment untouched
    if "-->" in s:
        head, sep, body = s.partition("-->")
        return head + sep + body.replace("{{PREFIX}}", prefix)
    return s.replace("{{PREFIX}}", prefix)

NAV = _partial("nav.html")
FOOTER = _partial("footer.html")

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — first friction</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="../design/brand.css?v=5">
</head>
<body>
{nav}
<article class="dispatch">
{body}
</article>
{footer}
</body>
</html>
"""

def inline(s):
    s = H.escape(s)
    # links first, before other markup can mangle the brackets
    # handles both https:// and gws:message-id: targets
    s = re.sub(r"\[([^\]]+)\]\((https?://[^\s)]+|gws:[^\s)]+)\)",
               r'<a href="\2" rel="noopener" target="_blank">\1</a>', s)
    s = re.sub(r"(?<=[^\x22\x27=>\w])(https?://[^\s<)]+)(\)?)(?![^<]*>)",
               lambda m: f'<a href="{m.group(1)}" rel="noopener" target="_blank">{m.group(1)}</a>{m.group(2)}', s)
    # "text (url)" form from draft.py: make the url clickable, keep the text
    s = re.sub(r"(?<=\S) \((https?://[^\s)]+)\)",
               r' (<a href="\1" rel="noopener" target="_blank">\1</a>)', s)
    # numbered citations -> superscript links to the Sources list (must run
    # after linkify so [text](url) is already an anchor):
    # [1], [1][2], ([1]) all become <sup><a href="#src-N">[N]</a>…</sup>
    def _cite(m):
        refs = "".join(f'<a href="#src-{n}">[{n}]</a>'
                       for n in re.findall(r"\[(\d+)\]", m.group(0)))
        return f'<sup class="cite-ref">{refs}</sup>'
    s = re.sub(r"(?:\[\d+\])+", _cite, s)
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

    # split the sources list off the reader copy
    sources = []
    if "\n## Sources" in text:
        text, src_block = text.split("\n## Sources", 1)
        for sl in src_block.strip().splitlines():
            m = re.match(r"^(\d+)\.\s+(\S+)\s*$", sl.strip())
            if m:
                sources.append((m.group(1), m.group(2)))

    out = []
    for ln in text.split("\n"):
        if ln.startswith("> "):
            body_ln = ln[2:]
            # the blockquote styling (orange rule + italic) already signals
            # "this is the newsletter's judgment" — the literal "Judgment:"
            # label is stripped from reader copy (it stays in the markdown
            # where the grounding gate requires it)
            body_ln = re.sub(
                r"^Judgment(?:, not sourced fact)?\s*[:\u2014]\s*", "",
                body_ln)
            out.append(f"<blockquote>{inline(body_ln)}</blockquote>")
        elif ln.startswith("## "):
            out.append(f"<h2>{inline(ln[3:])}</h2>")
        elif ln.startswith("# "):
            out.append(f"<h1>{inline(ln[2:])}</h1>")
        elif ln.strip() == "---":
            out.append("<hr>")
        elif ln.strip():
            out.append(f"<p>{inline(ln)}</p>")

    if sources:
        out.append('<h2 id="sources">Sources</h2>')
        out.append('<ol class="sources">')
        for n, url in sources:
            out.append(f'<li id="src-{n}"><a href="{H.escape(url)}" '
                       f'rel="noopener" target="_blank">{H.escape(url)}</a></li>')
        out.append('</ol>')

    # page title: the dispatch's own # heading (no series-number prefix)
    title = md_path.stem
    for ln in text.split("\n"):
        if ln.startswith("# "):
            title = re.sub(r"^Dispatch #\d+ — \w+: ", "", ln[2:].strip())
            break
    body = "\n".join(out)
    # dispatch header: tier badge + the publish timestamp (from the db's
    # stories.released_at — the .md front matter only has the draft date).
    # Deniz asked to see exactly WHEN each dispatch happened.
    tier_badge = "correlations" if meta.get("tier") == "paid" else "signals"
    released = released_at_for(md_path)
    stamp = (f' · published {released}' if released else "")
    body = (f'<p><span class="badge">{tier_badge}</span>'
            f'<span class="published-at">{H.escape(stamp)}</span></p>\n' + body)
    page = (PAGE.replace("{title}", H.escape(title)).replace("{desc}", H.escape(title))
                .replace("{body}", body)
                .replace("{nav}", _partial("nav.html", "../"))
                .replace("{footer}", _partial("footer.html", "../")))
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


def released_at_for(md_path):
    """The release timestamp for a published dispatch, from pipeline.db
    (stories.released_at, matched on the story_key = filename stem). None
    when the db has no row — the page then shows no timestamp."""
    try:
        import db
        con = db.connect()
        row = con.execute(
            "SELECT released_at FROM stories WHERE story_key=? "
            "ORDER BY id DESC LIMIT 1", (md_path.stem,)).fetchone()
        con.close()
        if row and row[0]:
            return row[0][:16].replace("T", " ") + " UTC"
    except Exception:
        pass
    return None

def regenerate_lists(published):
    """Rewrite the dispatch grid in index.html and the rows in archive.html
    from content/published/*.md, newest first. Blocks between stable markers
    are replaced; the rest of both pages is untouched."""
    import datetime
    rows = []
    # newest FIRST by real publish time (released_at), falling back to the
    # draft date — file mtimes lie after a renumbering pass
    def _sort_key(md):
        rel = released_at_for(md)
        if rel:
            return rel
        meta, _t, _s = meta_of(md)
        return meta.get("generated") or ""
    for md in sorted(published, key=_sort_key, reverse=True):
        meta, title, summary = meta_of(md)
        if not title:
            continue
        href = "dispatches/" + out_name(md)
        tier = "correlations" if meta.get("tier") == "paid" else "signals · free"
        theme = tier.split(" ·")[0]  # badge reflects tier: paid -> correlations
        date = meta.get("generated", datetime.date.today().isoformat())
        rel = released_at_for(md)
        if rel:
            date = rel  # show the real publish time, not the draft date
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


def check_chrome():
    """Fail if any page's nav/footer drifted from design/partials/. Catches
    hand-edits and stale generated pages before they ship."""
    import sys
    nav_t = (PARTIALS / "nav.html").read_text()
    foot_t = (PARTIALS / "footer.html").read_text()
    pages = [ROOT / "index.html", ROOT / "archive.html"] + sorted(OUT.glob("*.html"))
    bad = []
    for p in pages:
        if not p.exists():
            continue
        s = p.read_text()
        prefix = "" if p.parent == ROOT else "../"
        for label, tmpl in (("nav", nav_t), ("footer", foot_t)):
            # compare only the markup after the header comment; the comment's
            # {{PREFIX}} mention must not be substituted in generated pages
            body = tmpl.partition("-->")[2]
            want = body.replace("{{PREFIX}}", prefix)
            if want not in s:
                bad.append(f"{p.relative_to(ROOT)}: {label} differs from partial")
    if bad:
        print("CHROME DRIFT:")
        for b in bad:
            print(" ", b)
        sys.exit(1)
    print(f"chrome ok: {len(pages)} pages match design/partials/")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    published = sorted(REVIEW.glob("*.md"))
    for md in published:
        p = render(md)
        print("rendered", p.relative_to(ROOT))
    regenerate_lists(published)
    check_chrome()

if __name__ == "__main__":
    import sys
    if "--check" in sys.argv:
        check_chrome()
    else:
        main()
