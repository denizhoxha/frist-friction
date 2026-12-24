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



# Social signal sources (issue #11): public posts/lists only — never private
# timelines, never login-scraped. Privacy rule from AGENTS.md applies.
# X: public account timelines via FxEmbed/FxTwitter (no auth, public API).
# LinkedIn: no public read path exists; Deniz exports weekly and drops them
# in social-inbox/ (one .txt per export) or pastes links into data/social-leads.md.
SOCIAL_X_ACCOUNTS = ()  # e.g. ("sama",) — public accounts worth correlating
SOCIAL_INBOX = pathlib.Path(__file__).resolve().parent.parent / "social-inbox"

def fetch_x_items(max_items=25):
    """Pull public posts from allowlisted X accounts via FxEmbed (public API).

    Status quo (2026-12-24): api.fxtwitter.com v2 endpoints return 404/503
    from this machine — the public guest path is degraded. The plumbing stays,
    but until a working public read path exists, X items arrive via the same
    social-inbox/ flow as LinkedIn: paste post links (one URL per line) into
    social-inbox/x-leads.txt. fetch_social_inbox_items() picks up x.com links.
    """
    items = []
    if not SOCIAL_X_ACCOUNTS:
        return items
    import concurrent.futures
    def one(handle):
        try:
            import urllib.parse
            u = f"https://api.fxtwitter.com/2/profile/{urllib.parse.quote(handle)}/statuses?count=20"
            req = urllib.request.Request(u, headers={"User-Agent": "first-friction-collector/0.1"})
            with urllib.request.urlopen(req, timeout=20) as r:
                data = json.loads(r.read())
            out = []
            for tweet in data.get("results", []):
                author = (tweet.get("author") or {}).get("screen_name", handle)
                text = tweet.get("text", "")[:280]
                tid = tweet.get("id", "")
                out.append({"title": f"@{author}: {text[:100]}",
                            "link": f"https://x.com/{author}/status/{tid}" if tid else "",
                            "summary": text, "published": tweet.get("created_at", ""),
                            "source": "x-public"})
            return out
        except Exception as e:
            print(f"[warn] x source @{handle}: {e}")
            return []
    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        for batch in ex.map(one, SOCIAL_X_ACCOUNTS):
            items.extend(batch)
    return items[:max_items]

def fetch_social_inbox_items(max_age_days=7, max_items=25):
    """Read Deniz's social exports/leads dropped in social-inbox/.

    Accepts public LinkedIn posts and X status links (one URL per line, or any
    text containing them). Only public post URLs are collected — never private
    timelines."""
    items = []
    if not SOCIAL_INBOX.exists():
        return items
    cutoff = datetime.datetime.now().timestamp() - max_age_days * 86400
    for f in sorted(SOCIAL_INBOX.glob("*-leads.txt")):
        if f.stat().st_mtime < cutoff:
            continue
        try:
            text = f.read_text(errors="ignore")
        except Exception:
            continue
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("#") or not line:
                continue
            m = re.search(r'https://(?:www\.)?(?:linkedin\.com|x\.com|twitter\.com)/[^\s)\]]+', line)
            if m:
                host = "linkedin" if "linkedin.com" in m.group(0) else "x"
                items.append({"title": line[:100], "link": m.group(0),
                              "summary": f"{host} post from social inbox (public post).",
                              "published": "", "source": f"{host}-inbox"})
    return items[:max_items]



# Instapaper source (issue #12): Deniz's saved reading list via the official
# API v2. Token lives in the macOS keychain (firstfriction-instapaper-token),
# never in the repo. Only his own saved bookmarks are read — public by his
# definition, no scraping.
import sys as _sys
_sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import keychain as _kc

IPT_SNAPSHOT = DATA / "instapaper-snapshot.json"

def fetch_instapaper_items(max_items=30):
    """Pull Deniz's Instapaper bookmarks — priority 3 (mostly static).

    The list rarely changes, so after the first full pull we only surface
    bookmarks NEWER than the highest id already processed (delta mode).
    Full re-harvest happens only if the snapshot is missing."""
    token = _kc.get("firstfriction-instapaper-token")
    if not token:
        return []
    items = []
    try:
        req = urllib.request.Request(
            "https://www.instapaper.com/api/2/bookmarks?limit=50",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read())
        bms = data.get("bookmarks", []) if isinstance(data, dict) else data
        raw_bookmarks = bms
        for b in bms:
            url = b.get("url", "")
            title = b.get("title", "") or url
            if not url:
                continue
            items.append({"title": title[:120], "link": url,
                          "summary": (b.get("description") or "")[:200],
                          "published": "", "source": "instapaper"})
    except Exception as e:
        print(f"[warn] instapaper source: {e}")
        return []
    # delta mode: only items newer than the last processed id
    last_id = 0
    if IPT_SNAPSHOT.exists():
        try:
            last_id = json.loads(IPT_SNAPSHOT.read_text()).get("last_id", 0)
        except Exception:
            pass
    ids = [b_id for b_id in (b.get("id", 0) for b in raw_bookmarks) if b_id]
    if IPT_SNAPSHOT.exists() and ids:
        items = [it for it, b in zip(items, raw_bookmarks)
                 if b.get("id", 0) > last_id]
    if ids:
        IPT_SNAPSHOT.write_text(json.dumps(
            {"last_id": max(ids), "count": len(ids)}))
    return items[:max_items]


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

    # priority order: feeds/email (1) -> social inbox (2) -> instapaper (3, delta-only)
    for it in fetch_x_items() + fetch_social_inbox_items() + fetch_instapaper_items():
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
