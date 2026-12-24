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
    lines.append("> **The read:** the pattern across these "
                 f"{len(sources)} sources is the signal — interpretation, not reported fact.")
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
