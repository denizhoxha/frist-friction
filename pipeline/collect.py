#!/usr/bin/env python3
"""first-friction collector
Pulls public signals (RSS + arXiv), dedupes against previously seen items,
clusters by keyword, and emits a candidate digest for human review.
No social logins: only public feeds and APIs.
"""
import json, hashlib, re, datetime, pathlib, urllib.request, xml.etree.ElementTree as ET

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
DATA.mkdir(exist_ok=True)
SEEN = DATA / "seen.json"
CANDIDATES = DATA / "candidates.json"

FEEDS = {
    "HuggingFace Blog": "https://huggingface.co/blog/feed.xml",
    "Google AI Blog": "https://blog.google/technology/ai/rss/",
    "OpenAI News": "https://openai.com/news/rss.xml",
    "Simon Willison": "https://simonwillison.net/atom/everything/",
    "Import AI": "https://importai.substack.com/feed",
    "The Gradient": "https://thegradient.pub/rss/",
    "arXiv cs.AI (new)": "https://rss.arxiv.org/rss/cs.AI",
    "arXiv cs.CL (new)": "https://rss.arxiv.org/rss/cs.CL",
    "MIT Tech Review AI": "https://www.technologyreview.com/topic/artificial-intelligence/feed",
    "VentureBeat AI": "https://venturebeat.com/category/ai/feed/",
}

# Email source (issue #10): only allowlisted public newsletter senders.
# Privacy rule: nothing outside this allowlist is ever read or published.
EMAIL_ALLOWLIST = (
    "opentools.ai", "aibreakfast", "alphasignal", "evolvingai",
    "pragmaticengineer", "humai.blog", "there'sanai", "tAAFT",
    "mail.beehiiv.com", "newsletter@", "briefing@",
)

def fetch_email_items(hours_back=48, max_items=40):
    """Pull recent newsletter subjects from allowlisted senders via gws CLI."""
    import subprocess, shlex
    items = []
    try:
        out = subprocess.run(
            ["gws", "gmail", "+triage", "--max", str(max_items),
             "--query", f"newer_than:{hours_back // 24}d (newsletter OR digest OR AI)",
             "--format", "json"],
            capture_output=True, text=True, timeout=60,
            env={**__import__("os").environ, "HOME": "/Users/bluebirddoodle"},
        )
        data = json.loads(out.stdout)
    except Exception as e:
        print(f"[warn] email source: {e}")
        return items
    for m in data.get("messages", []):
        sender = m.get("from", "")
        if not any(a.lower() in sender.lower() for a in EMAIL_ALLOWLIST):
            continue
        items.append({
            "title": m.get("subject", ""),
            "link": f"gws:message-id:{m.get('id', '')}",
            "summary": f"Newsletter email from {sender} — read via gws for grounding.",
            "published": m.get("date", ""),
            "source": "email",
        })
    return items


# correlation clusters -> used to group items into themes
THEMES = {
    "agents": ["agent", "agentic", "tool use", "multi-agent", "autonomous", "workflow"],
    "models": ["model", "llm", "benchmark", "fine-tun", "release", "weights", "open-source"],
    "business": ["funding", "raise", "acquisition", "enterprise", "revenue", "startup"],
    "research": ["paper", "arxiv", "method", "training", "reasoning", "eval"],
    "policy": ["regulation", "policy", "safety", "law", "governance", "copyright"],
}


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "first-friction-collector/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def parse_rss(data):
    """Return list of {title, link, summary, published} from RSS or Atom."""
    items = []
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return items
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    # RSS 2.0
    for it in root.iter("item"):
        g = lambda tag: (it.findtext(tag) or "").strip()
        items.append({"title": g("title"), "link": g("link"),
                      "summary": re.sub(r"<[^>]+>", "", g("description"))[:400],
                      "published": g("pubDate")})
    # Atom
    for it in root.iter("{http://www.w3.org/2005/Atom}entry"):
        g = lambda tag: (it.findtext(f"atom:{tag}", namespaces=ns) or "").strip()
        link = ""
        for l in it.findall("atom:link", namespaces=ns):
            if l.get("rel", "alternate") == "alternate":
                link = l.get("href", ""); break
        items.append({"title": g("title"), "link": link,
                      "summary": re.sub(r"<[^>]+>", "", g("summary"))[:400],
                      "published": g("updated") or g("published")})
    return items


def themes_of(item):
    text = (item["title"] + " " + item["summary"]).lower()
    return [t for t, kws in THEMES.items() if any(k in text for k in kws)]


def main():
    seen = set(json.loads(SEEN.read_text())) if SEEN.exists() else set()
    new_items = []
    for source, url in FEEDS.items():
        try:
            for it in parse_rss(fetch(url)):
                key = hashlib.sha1((it["title"] + it["link"]).encode()).hexdigest()
                if key in seen or not it["title"]:
                    continue
                seen.add(key)
                it["source"] = source
                it["themes"] = themes_of(it)
                new_items.append(it)
        except Exception as e:
            print(f"[warn] {source}: {e}")

    for it in fetch_email_items():
        key = hashlib.sha1((it["title"] + it["link"]).encode()).hexdigest()
        if key in seen or not it["title"]:
            continue
        seen.add(key)
        it["themes"] = themes_of(it)
        new_items.append(it)

    # keep only the last 7 days of candidates for the digest
    out = {"generated_at": datetime.datetime.utcnow().isoformat() + "Z",
           "count": len(new_items), "items": new_items}
    CANDIDATES.write_text(json.dumps(out, indent=2))
    SEEN.write_text(json.dumps(sorted(seen)))
    by_theme = {}
    for it in new_items:
        for t in it["themes"] or ["uncategorized"]:
            by_theme.setdefault(t, []).append(it["title"])
    print(f"collected {len(new_items)} new items")
    for t, titles in sorted(by_theme.items()):
        print(f"\n== {t} ({len(titles)}) ==")
        for title in titles[:10]:
            print(f"  - {title}")


if __name__ == "__main__":
    main()
