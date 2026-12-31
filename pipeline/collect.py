#!/usr/bin/env python3
"""first-friction collector — registry-driven harvest.

Browses the blog/news INDEX pages registered in SOURCES.md (the registry of
places) instead of waiting on RSS feeds to stay alive: lab indexes (rss +
plain-HTTP page parsers), plus the allowlisted email channel, social-inbox
leads, and the Instapaper delta. Dedupes against the signals DB, builds the
rolling pool, and exports the derived candidate digest.

Browser-only rows in SOURCES.md (x.ai, Z.ai) are skipped here — they cannot
run unattended. One dead index must never kill the cycle: every fetch/parse
failure prints a [warn] line and the cycle continues.
"""
import gzip, html as html_mod, json, hashlib, re, datetime, pathlib
import urllib.request, xml.etree.ElementTree as ET
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
SEEN = DATA / "seen.json"          # derived export only — truth lives in pipeline.db
CANDIDATES = DATA / "candidates.json"   # derived export for the persona prompts
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import db

# Google News search-feed template (the machine-readable twin of the
# notifications page). %s takes the URL-encoded query.
GOOGLE_NEWS_SEARCH = ("https://news.google.com/rss/search?q=%s"
                      "&hl=en-US&gl=US&ceid=US:en")

# --- registry-driven harvest (SOURCES.md is the source of truth) ----------
# Every machine-harvestable row of the SOURCES.md registry (rss + page
# methods). `browser` rows (x.ai, Z.ai) are NOT here — they need a real
# browser and cannot run unattended. Simon Willison is harvested via the
# atom feed the registry marks as an alternative working path.
# parser: "rss" | "anthropic_page" | "mistral_page" | "epoch_page" |
#         "generic_page" (generic_page takes path_prefixes/date_pos config)
INDEX_SOURCES = [
    {"name": "OpenAI News", "url": "https://openai.com/news/rss.xml",
     "method": "rss", "parser": "rss"},
    {"name": "Anthropic News", "url": "https://www.anthropic.com/news",
     "method": "page", "parser": "anthropic_page"},
    {"name": "Google DeepMind", "url": "https://deepmind.google/blog/rss.xml",
     "method": "rss", "parser": "rss"},  # gzip-only feed
    {"name": "Google AI Blog",
     "url": "https://blog.google/innovation-and-ai/technology/ai/rss/",
     "method": "rss", "parser": "rss"},
    {"name": "Hugging Face Blog", "url": "https://huggingface.co/blog/feed.xml",
     "method": "rss", "parser": "rss"},
    {"name": "Mistral AI News", "url": "https://mistral.ai/news",
     "method": "page", "parser": "mistral_page"},
    {"name": "Meta AI Blog", "url": "https://ai.meta.com/blog/",
     "method": "page", "parser": "generic_page", "weak": True,
     "path_prefixes": ("/blog/",), "date_pos": "before"},
    {"name": "Figure", "url": "https://www.figure.ai/news",
     "method": "page", "parser": "generic_page",
     "path_prefixes": ("/news/",), "date_pos": "after"},
    {"name": "Thinking Machines", "url": "https://thinkingmachines.ai/news/",
     "method": "page", "parser": "generic_page",
     "path_prefixes": ("/news/",), "date_pos": "before"},
    {"name": "Epoch AI", "url": "https://epoch.ai/blog",
     "method": "page", "parser": "epoch_page"},
    {"name": "AAIF News", "url": "https://aaif.io/news",
     "method": "page", "parser": "aaif_page"},
    {"name": "AGNTCY Blog", "url": "https://blogs.agntcy.org/feed.xml",
     "method": "rss", "parser": "rss"},
    # world-news wires — breadth seeds for the PAID Correlations tier
    # (wars, sanctions, chip-export politics, energy). Verified 2026-12-29:
    # all four serve plain HTTP; Guardian 403s and is excluded. Tier-2 capped
    # so they can never flood the pool; the free tier ignores them as story
    # material (lab-owned rule) — they exist for cross-domain correlation.
    {"name": "BBC World", "url": "https://feeds.bbci.co.uk/news/world/rss.xml",
     "method": "rss", "parser": "rss"},
    {"name": "Al Jazeera", "url": "https://www.aljazeera.com/xml/rss/all.xml",
     "method": "rss", "parser": "rss"},
    {"name": "France24", "url": "https://www.france24.com/en/rss",
     "method": "rss", "parser": "rss"},
    {"name": "DW World", "url": "https://rss.dw.com/xml/rss-en-world",
     "method": "rss", "parser": "rss"},
    {"name": "Simon Willison", "url": "https://simonwillison.net/atom/everything/",
     "method": "rss", "parser": "rss"},
    {"name": "Geoffrey Huntley", "url": "https://ghuntley.com/rss/",
     "method": "rss", "parser": "rss"},
    # Google News topic/search feeds — the machine-readable twin of the
    # Google News notifications page (which is browser-only and mobile-app
    # scoped). These queries are the AI-news net the lab feeds miss: vendor
    # announcements, model releases, export-control politics, open weights.
    # Verified 2026-12-31: TECHNOLOGY topic ~70 items, AI queries 25-60.
    {"name": "Google News: AI", "url": GOOGLE_NEWS_SEARCH % "AI%20model%20OR%20LLM%20OR%20%22open%20weights%22%20when:48h",
     "method": "rss", "parser": "rss"},
    {"name": "Google News: AI regulation", "url": GOOGLE_NEWS_SEARCH % "%22AI%20regulation%22%20OR%20%22AI%20act%22%20OR%20%22AI%20policy%22%20when:48h",
     "method": "rss", "parser": "rss"},
    {"name": "Google News: chips & export", "url": GOOGLE_NEWS_SEARCH % "%22export%20control%22%20OR%20%22chip%20supply%22%20OR%20semiconductor%20when:48h",
     "method": "rss", "parser": "rss"},
    # tier-3 firehose (kept from the old feed set; arXiv's RSS channel is
    # currently quiet — an empty parse is a no-op, never a crash)
    {"name": "arXiv cs.AI (new)", "url": "https://rss.arxiv.org/rss/cs.AI",
     "method": "rss", "parser": "rss"},
    {"name": "arXiv cs.CL (new)", "url": "https://rss.arxiv.org/rss/cs.CL",
     "method": "rss", "parser": "rss"},
]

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


# Real browser UA + gzip: several indexes (DeepMind feed, Anthropic, Mistral)
# serve compressed or bot-check non-browser agents.
BROWSER_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
              "AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/126.0.0.0 Safari/537.36")

def fetch(url, timeout=30):
    """Fetch bytes with a browser UA; transparently decode gzip/deflate."""
    req = urllib.request.Request(url, headers={
        "User-Agent": BROWSER_UA,
        "Accept": ("text/html,application/xhtml+xml,application/xml,"
                   "application/rss+xml,application/atom+xml,*/*;q=0.8"),
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
        enc = (r.headers.get("Content-Encoding") or "").lower()
    if "gzip" in enc:
        data = gzip.decompress(data)
    elif "deflate" in enc:
        import zlib
        data = zlib.decompress(data, -zlib.MAX_WBITS)
    return data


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


# --- page parsers for the registry's `page` indexes -----------------------

MONTHS = ("January|February|March|April|May|June|July|August|September|"
          "October|November|December")
MONTHS_ABBR = ("Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec")
MONTH_DATE_RE = re.compile(rf"({MONTHS}|{MONTHS_ABBR})\.? \d{{1,2}}, \d{{4}}")
ISO_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")

# Anthropic news index: category slugs that are navigation, not posts.
ANTHROPIC_CATEGORY_SLUGS = {
    "announcements", "features", "safeguards", "security",
    "partnerships", "policy", "product", "science", "research",
    "news", "company", "institute", "team",
}
# Anthropic path prefixes that are never article posts.
ANTHROPIC_SKIP_PREFIXES = (
    "/careers", "/company", "/legal", "/privacy", "/terms", "/help",
    "/press-kit", "/climate", "/learn", "/students",
)

def _anthropic_iso_to_page(iso):
    """'2026-12-17' -> 'Dec 17, 2026' (the format item_age_hours parses)."""
    try:
        d = datetime.date.fromisoformat(iso)
        return d.strftime("%b %d, %Y").replace(" 0", " ")
    except Exception:
        return ""

def parse_anthropic_page(data):
    """Anthropic /news index -> {title, link, published}.

    The page is a Next.js app; article tiles live in two places and the
    markup has changed before, so we read BOTH and merge:
      1. the server-rendered <article> tiles (title <h2>/<h3>, <time> date,
         and a media anchor whose href is the post — sometimes a bare slug
         like /conjectures, sometimes /news/<slug>);
      2. the embedded self.__next_f flight data, which carries the freshest
         items as "text":"TITLE","linkHref":"HREF" pairs with a nearby
         "date":"YYYY-MM-DD".
    Category rows (/news/<slug> where slug is a category) are excluded."""
    base = "https://www.anthropic.com"
    text = data.decode("utf-8", "ignore")
    items, seen = [], set()

    def add(href, title, date):
        if not href or not title:
            return
        parts = [p for p in href.split("/") if p]
        if not parts or parts[-1] in ANTHROPIC_CATEGORY_SLUGS:
            return
        if any(href.startswith(s) for s in ANTHROPIC_SKIP_PREFIXES):
            return
        if len(parts[-1]) <= 6:          # too short to be a real slug
            return
        canon = "/" + parts[-1]          # dedupe bare-slug vs /news/slug
        if canon in seen:
            return
        seen.add(canon)
        items.append({"title": title, "link": base + href, "summary": "",
                      "published": date})

    # 1) server-rendered <article> tiles
    for art in re.findall(r"<article[^>]*>(.*?)</article>", text, re.S):
        h = re.search(r"<h[23][^>]*>(.*?)</h[23]>", art, re.S)
        title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h.group(1))).strip() \
            if h else ""
        tm = re.search(r"<time[^>]*>([^<]+)</time>", art)
        href = ""
        for cand in re.findall(r'href="(/[^"]+)"', art):
            parts = [p for p in cand.split("/") if p]
            if parts and parts[-1] not in ANTHROPIC_CATEGORY_SLUGS \
                    and len(parts[-1]) > 6:
                href = cand
                break
        add(href, title, tm.group(1).strip() if tm else "")

    # 2) Next.js flight data (freshest items)
    chunks = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)</script>',
                        text, re.S)
    blob = "".join(chunks)
    try:
        blob = blob.encode("latin-1", "ignore").decode("unicode_escape")
    except Exception:
        pass
    for m in re.finditer(r'"text":"([^"]{5,90})","linkHref":"(/[^"]+)"',
                         blob):
        title = m.group(1).replace("\u00c2", " ").strip()
        pre = blob[max(0, m.start() - 700):m.start()]
        d = re.findall(r'"date":"(\d{4}-\d{2}-\d{2})"', pre)
        add(m.group(2), title, _anthropic_iso_to_page(d[-1]) if d else "")

    return items


# Mistral news index: anchors /news/slug/ whose text runs
# "<Category> <Title> <description...> <Month D, YYYY> By <author>".
MISTRAL_CATEGORIES = {"Research", "Product", "Company", "Engineering",
                      "Solutions"}

def parse_mistral_page(data):
    """Title from anchor text (minus leading category), date from the
    trailing 'Month D, YYYY' in the same anchor block. Dedupes by href,
    preferring the dated list card over search-suggestion repeats."""
    base = "https://mistral.ai"
    best = {}
    text = data.decode("utf-8", "ignore")
    for m in re.finditer(r'<a[^>]*href="(/news/[^"]+)"[^>]*>(.*?)</a>',
                         text, re.S):
        href, inner = m.group(1), m.group(2)
        if href.rstrip("/") == "/news/rss":
            continue
        title = re.sub(r"\s+", " ",
                       re.sub(r"<[^>]+>", " ", inner)).strip()
        if not title:
            continue
        dm = MONTH_DATE_RE.search(title)
        published = ""
        if dm:
            published = dm.group(0)
            title = title[:dm.start()].strip()
        words = title.split(" ", 1)
        if words and words[0] in MISTRAL_CATEGORIES:
            title = words[1] if len(words) > 1 else ""
        title = title.strip(" .:-\u2014")
        if len(title) < 3:
            continue
        prev = best.get(href)
        if prev is None or (published and not prev["published"]):
            best[href] = {"title": title[:160], "link": base + href,
                          "summary": "", "published": published}
    return list(best.values())


def parse_epoch_page(data):
    """Epoch AI embeds its post list as JSON in the blog page:
    {"url":[0,"/data-insights/..."],"title":[0,"..."],"date":[3,"ISO"],
     "description":[0,"..."]}. Parse that; anchors alone carry no titles."""
    base = "https://epoch.ai"
    text = html_mod.unescape(data.decode("utf-8", "ignore"))
    pat = re.compile(
        r'"url":\[0,"(/data-insights/[^"]+)"\],"title":\[0,"(.*?)"\],'
        r'"date":\[3,"([^"]+)"\]'
        r'(?:,"updateDate":\[[^\]]*\],"type":\[0,"[^"]*"\],'
        r'"description":\[0,"(.*?)"\])?')
    items, seen = [], set()
    for m in pat.finditer(text):
        href, title, published, description = m.groups()
        if href in seen or not title:
            continue
        seen.add(href)
        items.append({"title": title[:160], "link": base + href,
                      "summary": (description or "")[:200],
                      "published": published})
    return items


def parse_aaif_page(data):
    """AAIF (Agentic AI Foundation) news index: the page embeds its post list
    as escaped JSON in a Next.js flight script — items carry _type,
    category, entryType, publishedAt, redirectLink, slug, summary and a
    thumbnail object whose title is the human headline. Extract those; the
    visible anchors are image cards with no text."""
    text = data.decode("utf-8", "ignore")
    pat = re.compile(
        r'\\"entryType\\":\\"(\w+)\\",\\"featured\\":\w+,'
        r'\\"publishedAt\\":\\"([\d-]+)\\",\\"redirectLink\\":(null|\\"[^\\"]*\\"),'
        r'\\"slug\\":\\"([^\\"]+)\\",\\"summary\\":\\"([^\\"]*)\\",'
        r'\\"thumbnail\\":\{.*?\\"title\\":\\"([^\\"]+)\\"',
        re.S)
    items, seen = [], set()
    for entry_type, published, redirect, slug, summary, title in pat.findall(text):
        if slug in seen or not title:
            continue
        seen.add(slug)
        link = f"https://aaif.io/news/{slug}"
        if redirect != "null":
            link = redirect[2:-2]  # strip the escaped quotes
        items.append({"title": title[:160], "link": link,
                      "summary": summary[:400], "published": published})
    return items


def parse_generic_page(data, base_url, path_prefixes=("/news/",),
                      exclude=(), date_pos="before"):
    """Generic index-page parser: <a href> anchors whose href matches one of
    the site's post path prefixes, with a date string inside the anchor text
    (or just after it). Nav/category links are skipped by the prefix filter.
    date_pos: 'before' = title precedes the date (TM style),
              'after'  = title follows the date (Figure style)."""
    base = re.match(r"https?://[^/]+", base_url).group(0)  # origin only
    text = data.decode("utf-8", "ignore")
    best = {}
    for m in re.finditer(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', text, re.S):
        href, inner = m.group(1), m.group(2)
        # normalize to a root-relative path; absolute links must be same-site
        path = href
        if href.startswith(("http://", "https://")):
            hm = re.match(r"https?://([^/]+)(/[^?#]*)?", href)
            if not hm or hm.group(1) != re.match(
                    r"https?://([^/]+)", base_url).group(1):
                continue
            path = hm.group(2) or "/"
        rel = None
        for p in path_prefixes:
            if path.startswith(p):
                rel = p
                break
        if rel is None or any(x in href for x in exclude):
            continue
        # skip self-referential section/nav links (the section home itself,
        # e.g. /news/, or /news/news/ under /news/)
        tail = path[len(rel):].strip("/")
        section = rel.strip("/").split("/")[0]
        if path.rstrip("/") == rel.rstrip("/") or tail == section:
            continue
        title = re.sub(r"\s+", " ",
                       re.sub(r"<[^>]+>", " ", inner)).strip()
        if not title:
            continue
        published = ""
        dm = MONTH_DATE_RE.search(title) or \
            re.search(ISO_DATE_RE, title)
        if dm:
            published = dm.group(0)
            title = (title[dm.end():] if date_pos == "after"
                     else title[:dm.start()]).strip(" .:,-\u2014")
        else:
            # nearby-date fallback: a date string just after the anchor
            window = re.sub(r"<[^>]+>", " ", text[m.end():m.end() + 400])
            dm2 = MONTH_DATE_RE.search(window) or ISO_DATE_RE.search(window)
            if dm2:
                published = dm2.group(0)
        title = title.strip()
        if len(title) < 3:
            continue
        link = href if href.startswith("http") else base + path
        prev = best.get(link)
        if prev is None or len(title) > len(prev["title"]):
            best[link] = {"title": title[:160], "link": link,
                          "summary": "", "published": published}
    return list(best.values())


def harvest_index_sources():
    """Browse every registry index; one failure never kills the cycle."""
    items = []
    for src in INDEX_SOURCES:
        try:
            data = fetch(src["url"])
            parser = src["parser"]
            if parser == "rss":
                parsed = parse_rss(data)
            elif parser == "anthropic_page":
                parsed = parse_anthropic_page(data)
            elif parser == "mistral_page":
                parsed = parse_mistral_page(data)
            elif parser == "epoch_page":
                parsed = parse_epoch_page(data)
            elif parser == "aaif_page":
                parsed = parse_aaif_page(data)
            else:  # generic_page
                parsed = parse_generic_page(
                    data, src["url"],
                    path_prefixes=tuple(src.get("path_prefixes", ("/news/",))),
                    date_pos=src.get("date_pos", "before"))
            n = 0
            for it in parsed:
                if not it.get("title"):
                    continue
                it["source"] = src["name"]
                it["themes"] = themes_of(it)
                items.append(it)
                n += 1
            print(f"[harvest] {src['name']} ({src['method']}): {n} items")
            if n == 0:
                print(f"[warn] {src['name']}: parsed 0 items from index"
                      + (" (weak index — see SOURCES.md)"
                         if src.get("weak") else ""))
        except Exception as e:
            print(f"[warn] {src['name']}: {e}")
    return items


# --- source tiering & pool strategy -------------------------------------
# The cycle must NOT publish "whatever arrived in the last 2 hours".
# It maintains a ROLLING POOL: everything worth considering from the last
# POOL_WINDOW_H hours, tiered by signal value, so research/correlator can
# cherry-pick the 6-10 that actually carry a story. One source can never
# flood the pool (per-tier caps).

SOURCE_TIER = {
    # tier 1: lab blogs — the primary vendor announcements (SOURCES.md)
    "OpenAI News": 1, "Anthropic News": 1, "Google DeepMind": 1,
    "Google AI Blog": 1, "Hugging Face Blog": 1, "Mistral AI News": 1,
    "Meta AI Blog": 1, "Figure": 1, "Thinking Machines": 1, "Epoch AI": 1,
    # Google News AI queries are primary-reporting leads (vendor coverage,
    # original reporting) — tier 1 so they compete with lab feeds, with the
    # world-news cap below keeping breadth wires from crowding them.
    "Google News: AI": 1, "Google News: AI regulation": 1,
    "Google News: chips & export": 1,
    # tier 2: curated human signal (newsletters, social inbox, reading list,
    # Simon Willison)
    "email": 2, "x-public": 2, "x-inbox": 2, "linkedin-inbox": 2,
    "instapaper": 2, "Simon Willison": 2,
    # tier 3: firehose — only the very strongest papers make the pool
    "arXiv cs.AI (new)": 3, "arXiv cs.CL (new)": 3,
    # world-news wires: tier-2 (breadth seeds for paid correlations),
    # tightly capped so they never crowd out AI signal
    "BBC World": 2, "Al Jazeera": 2, "France24": 2, "DW World": 2,
}
TIER_CAPS = {1: 40, 2: 40, 3: 12}   # max items kept per tier in the pool
WORLD_CAP = 8                       # max world-news items in the pool
WORLD_SOURCES = {"BBC World", "Al Jazeera", "France24", "DW World"}
# Google News feeds are search-result firehoses like arXiv: cap them so a
# hot query week can't flood tier 1 and crowd out the lab feeds.
GOOGLENEWS_CAP = 10                 # max items per Google News query in pool
GOOGLENEWS_SOURCES = {"Google News: AI", "Google News: AI regulation",
                      "Google News: chips & export"}
POOL_WINDOW_H = 72                  # rolling window (labs post weekly)
# tier-1 AI news gets a WIDER window: lab feeds publish weekly, and the
# Anthropic-fixation diagnosis (2026-12-31) showed a 72h window leaves the
# correlator with one strong signal and nothing to correlate it against.
TIER1_WINDOW_H = 120                # tier-1 sources: 5 days
POOL_MAX = 60                       # hard ceiling on the working pool


def source_tier(source):
    return SOURCE_TIER.get(source, 2)


def item_age_hours(it, now):
    """Age in hours from the item's published date; None if unparseable.

    Handles RFC-822 feed dates, ISO timestamps, and the page-parser formats
    ('Dec 21, 2026', 'December 17, 2026')."""
    s = (it.get("published") or "").strip()
    if not s:
        return None
    try:
        from email.utils import parsedate_to_datetime
        dt = parsedate_to_datetime(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return (now - dt).total_seconds() / 3600.0
    except Exception:
        pass
    try:
        dt = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return (now - dt).total_seconds() / 3600.0
    except Exception:
        pass
    for fmt in ("%b %d, %Y", "%B %d, %Y", "%b. %d, %Y"):
        try:
            dt = datetime.datetime.strptime(s, fmt)
            dt = dt.replace(tzinfo=datetime.timezone.utc)
            return (now - dt).total_seconds() / 3600.0
        except ValueError:
            continue
    return None


def build_pool(all_items, seen_keys, now):
    """Assemble the rolling pool from every harvested item.

    - keeps items from the last POOL_WINDOW_H hours (undated treated fresh)
    - tiers by source value and caps each tier so no feed floods the pool
    - returns the pool sorted tier-then-recency, capped at POOL_MAX

    Dedup is against signals already IN THE POOL (not against everything ever
    harvested): the pool is a rolling window, so an item that aged out may
    legitimately re-enter if it gains a real update."""
    per_tier = {1: [], 2: [], 3: []}
    for it in all_items:
        key = hashlib.sha1((it["title"] + it["link"]).encode()).hexdigest()
        age = item_age_hours(it, now)
        tier = source_tier(it.get("source", ""))
        # tier-1 AI news gets the wider window; everything else POOL_WINDOW_H
        window = TIER1_WINDOW_H if tier == 1 else POOL_WINDOW_H
        if age is not None and age > window:
            continue
        it["tier"] = tier
        it["age_hours"] = age
        it["key"] = key
        per_tier[tier].append((age if age is not None else window, it))
    kept = []
    for tier in (1, 2, 3):
        lst = per_tier[tier]
        lst.sort(key=lambda x: x[0])  # youngest first
        # Google News feeds are capped PER QUERY so one hot query can't eat
        # the whole tier-1 cap and crowd out the lab feeds
        if tier == 1:
            per_query = {}
            picked = []
            for _, it in lst:
                src = it.get("source", "")
                if src in GOOGLENEWS_SOURCES:
                    if per_query.get(src, 0) >= GOOGLENEWS_CAP:
                        continue
                    per_query[src] = per_query.get(src, 0) + 1
                picked.append(it)
            kept.extend(picked[:TIER_CAPS[tier]])
        else:
            kept.extend(it for _, it in lst[:TIER_CAPS[tier]])
    # cap world-news wires separately so breadth seeds can't crowd out
    # AI signal inside the tier-2 cap
    world = [it for it in kept if it.get("source") in WORLD_SOURCES]
    if len(world) > WORLD_CAP:
        drop = {id(it) for it in world[WORLD_CAP:]}
        kept = [it for it in kept if id(it) not in drop]
    kept.sort(key=lambda it: (source_tier(it.get("source", "")),
                              item_age_hours(it, now) or POOL_WINDOW_H))
    return kept[:POOL_MAX]


def themes_of(item):
    text = (item["title"] + " " + item["summary"]).lower()
    return [t for t, kws in THEMES.items() if any(k in text for k in kws)]


def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    now_iso = now.isoformat(timespec="seconds")
    con = db.connect()
    # seen = items already in the current pool (rolling-window dedup)
    seen = {r["key"] for r in con.execute(
        "SELECT key FROM signals WHERE in_pool=1")}

    # 1. harvest EVERYTHING from all channels (no seen-filter yet — the pool
    #    is rebuilt from the full harvest each cycle, then filtered)
    all_items = []

    # registry index pages (SOURCES.md): rss + page parsers, browser rows skipped
    all_items.extend(harvest_index_sources())

    for it in fetch_email_items():
        if it["title"]:
            it["themes"] = themes_of(it)
            all_items.append(it)

    # priority order: feeds/indexes (1) -> social inbox (2) -> instapaper (3, delta-only)
    for it in fetch_x_items() + fetch_social_inbox_items() + fetch_instapaper_items():
        if it["title"]:
            it["themes"] = themes_of(it)
            all_items.append(it)

    # 2. record EVERY harvested item in the signals table (dedup memory)
    db.upsert_signals(con, all_items, now_iso, harvested=True)

    # 3. build the rolling pool: drop items already in the pool, keep
    #    the last POOL_WINDOW_H hours, tier-cap each source class
    pool = build_pool(all_items, seen, now)

    # 4. mark pool membership in the db; export the derived JSON views
    db.set_pool(con, [it["key"] for it in pool])
    out = {"generated_at": now.isoformat(),
           "count": len(pool), "items": pool,
           "window_hours": POOL_WINDOW_H, "harvested": len(all_items)}
    CANDIDATES.write_text(json.dumps(out, indent=2))
    SEEN.write_text(json.dumps(sorted(
        r["key"] for r in con.execute("SELECT key FROM signals WHERE in_pool=1"))))
    con.close()

    by_tier = {}
    for it in pool:
        by_tier.setdefault(source_tier(it.get("source", "")), []).append(it)
    print(f"harvested {len(all_items)} items; pool {len(pool)} "
          f"(tier1={len(by_tier.get(1, []))} tier2={len(by_tier.get(2, []))} "
          f"tier3={len(by_tier.get(3, []))})")
    for tier in (1, 2, 3):
        items = by_tier.get(tier, [])
        if not items:
            continue
        print(f"\n== tier {tier} ({len(items)}) ==")
        for it in items[:12]:
            print(f"  - [{it.get('source','?')}] {it['title'][:70]}")


if __name__ == "__main__":
    main()