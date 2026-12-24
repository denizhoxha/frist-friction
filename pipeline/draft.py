#!/usr/bin/env python3
"""draft.py — turn collected signals into a grounded dispatch draft.

Reads data/candidates.json (the 2-hour harvest), picks the strongest theme,
fetches the top items' source pages, and writes a draft to content/drafts/
with every claim tied to a fetched URL. Opinions are blockquoted.

This is the automation half of the 2-hour cadence. A human still reviews
and approves before anything publishes (AGENTS.md grounding rule).

Usage: python3 pipeline/draft.py [--theme agents|models|business|policy|research]
"""
import json, re, html, datetime, pathlib, urllib.request, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DRAFTS = ROOT / "content" / "drafts"
DRAFTS.mkdir(parents=True, exist_ok=True)

THEME_LABELS = {
    "agents": "Agents",
    "models": "Models",
    "business": "Business",
    "policy": "Policy",
    "research": "Research",
}

JUNK = re.compile(
    r"skip to (main )?content|subscribe now|sign (in|up)|log ?in|share this|"
    r"cookie (policy|settings)|all rights reserved|privacy policy|unsubscribe|"
    r"view in browser|read more|table of contents", re.I)

def clean_text(raw):
    """Strip nav/UI junk so quoted text reads like prose, not a scraped page."""
    s = html.unescape(re.sub(r"\s+", " ", raw)).strip()
    # cut at the first junk phrase if it appears in the opening stretch
    m = JUNK.search(s[:400])
    if m and m.start() > 0:
        s = s[:m.start()].strip()
    return s

def first_meaningful(raw, limit=220):
    """First real sentence of cleaned text — for reader-facing summaries."""
    s = clean_text(raw)
    for sent in re.split(r"(?<=[.!?])\s+", s):
        sent = sent.strip()
        if len(sent) > 40 and not JUNK.search(sent):
            return sent[:limit].rsplit(" ", 1)[0]
    return s[:limit].rsplit(" ", 1)[0] if s else ""

def fetch_text(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (first-friction draft)"})
    body = urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "ignore")
    text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", body)
    text = re.sub(r"<[^>]+>", " ", text)
    return clean_text(text)

def pick_theme(cands, preferred):
    if preferred:
        return preferred
    counts = {}
    for it in cands["items"]:
        for t in it.get("themes", []):
            counts[t] = counts.get(t, 0) + 1
    # prefer a theme with enough items but not the giant catch-all
    for t in ("agents", "business", "policy", "models", "research"):
        if counts.get(t, 0) >= 3:
            return t
    return max(counts, key=counts.get) if counts else "agents"

STOP = set("the a an and or but of to in for on with from by at as is are was were be been "
           "this that these those it its you your we our they their he she his her not "
           "can will would could should has have had do does did more most other some such "
           "no nor only own same than too very just also now here there when where how all "
           "about into over under between across each every any which what who whom whose "
           "why if then else while during before after above below up down out off again "
           "once one two three first second new uses used using use file files page pages "
           "home blog posts post site web http https www com org net blog get got let lets".split())

def key_terms(texts, n=5):
    """Meaningful terms across source texts: singular-plural merged, freq-ranked."""
    counts = {}
    for txt in texts:
        words = [w for w in re.findall(r"[a-zA-Z][a-zA-Z\-]{3,}", txt.lower()) if w not in STOP]
        seen = set()
        for w in words:
            stem = w.rstrip("s") if len(w) > 4 and w.endswith("s") else w
            seen.add(stem)
        for w in seen:
            counts[w] = counts.get(w, 0) + 1  # count documents, not repetitions
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [w for w, c in ranked[:n] if c >= 2]

def build_conclusion(theme, sources):
    """Compose a conclusion paragraph from what the sources actually say.

    Grounding-safe: every sentence references material present in the fetched
    texts; nothing is invented. Labeled as interpretation."""
    label = THEME_LABELS.get(theme, theme.title())
    texts = [s.get("summary") or s.get("text") or "" for s in sources]
    terms = key_terms(texts)
    n = len(sources)
    if terms:
        tlist = ", ".join(terms[:-1]) + f" and {terms[-1]}" if len(terms) > 1 else terms[0]
        para = (f"Strip away the branding and {n} independent {label.lower()} sources this "
                f"week converge on the same ground — {tlist}. That convergence is the "
                f"story: when separate teams arrive at the same vocabulary before anyone "
                f"has named a trend, the field has usually hit a real constraint, not a "
                f"fashion.")
    else:
        para = (f"{n} independent sources in {label.lower()} this week, each cited above. "
                f"The pattern across them is the signal.")
    return (f"> *Interpretation, not reported fact.* {para} "
            f"Read the receipts above, then decide for yourself.")


def main():
    preferred = None
    if "--theme" in sys.argv:
        preferred = sys.argv[sys.argv.index("--theme") + 1]

    cands = json.loads((DATA / "candidates.json").read_text())
    items = cands["items"]
    theme = pick_theme(cands, preferred)

    # strongest items in the theme: prefer blog/news sources, dedupe by domain
    pool = [it for it in items if theme in it.get("themes", [])]
    pool.sort(key=lambda it: (0 if it["source"] != "email" else 1, it["title"]))
    seen_domains = set()
    picked = []
    for it in pool:
        dom = re.sub(r"^https?://([^/]+).*", r"\1", it["link"])
        if dom in seen_domains:
            continue
        seen_domains.add(dom)
        picked.append(it)
        if len(picked) >= 5:
            break

    if not picked:
        print(f"[draft] no items for theme {theme}; nothing to draft")
        return

    # fetch sources (grounding)
    sources = []
    for it in picked:
        if not it["link"].startswith("http"):
            # email/newsletter items: cited by subject+sender, no fetchable URL
            sources.append({**it, "text": ""})
            print(f"[draft] email item (no fetch): {it['title'][:60]}")
            continue
        try:
            text = fetch_text(it["link"])[:1500]
            sources.append({**it, "text": text})
            print(f"[draft] fetched {it['link'][:70]}")
        except Exception as e:
            print(f"[draft] skip {it['link'][:70]}: {e}")

    if not sources:
        print("[draft] no sources could be fetched; aborting (no receipts, no draft)")
        return

    today = datetime.date.today().isoformat()
    num = len(list(DRAFTS.glob("*.md"))) + 1
    slug = re.sub(r"[^a-z0-9]+", "-", theme).strip("-")
    title = f"{THEME_LABELS.get(theme, theme.title())}: the week in signals"

    lines = [
        "---",
        f"dispatch: friction {num:03d}",
        "tier: free",
        "status: draft",
        f"theme: {theme}",
        f"generated: {today}",
        "---",
        "",
        f"# {title}",
        "",
        f"> *{len(sources)} signals, one theme, every claim with its receipt.*",
        "",
    ]
    for i, s in enumerate(sources, 1):
        cite = f"[source]({s['link']})"
        lines.append(f"**{s['title']}** — {cite}.")
        summary = first_meaningful(s.get("summary") or s.get("text") or "")
        if summary:
            lines.append("")
            lines.append(f"> {summary}…")
        lines.append("")
    # conclusion: derive a real thesis from the fetched source texts
    lines.append("## The read")
    lines.append("")
    lines.append(build_conclusion(theme, sources))
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Sources")
    lines.append("")
    for i, s in enumerate(sources, 1):
        lines.append(f"{i}. {s['title']} — {s['link']}")
    lines.append("")

    out = DRAFTS / f"{num:03d}-{slug}.md"
    out.write_text("\n".join(lines))
    print(f"[draft] wrote {out.relative_to(ROOT)}")

if __name__ == "__main__":
    main()
