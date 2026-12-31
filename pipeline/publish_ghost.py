#!/usr/bin/env python3
"""publish_ghost.py — mirror gate-passed dispatches to a Ghost site.

Second publishing channel: every dispatch in content/published/ (the site's
source of truth, grounding-gated by verify_draft.py) is published to
https://firstfriction.com/ via the Ghost Admin API. No per-dispatch
approval — same rule as the site channel; the grounding gate is the only
barrier.

Idempotency: the Ghost post id per dispatch is stored in the stories table
(ghost_post_id column, added by the idempotent migration below). Re-running
updates the existing post instead of creating a duplicate.

Auth: Ghost Admin API integration key, stored in the macOS keychain under
service `firstfriction-ghost-key` (same pattern as the Buttondown key). The
key is `id:secret`; this script mints a short-lived HS256 JWT per request.

Usage:
  python3 pipeline/publish_ghost.py                 # sync all unpublished
  python3 pipeline/publish_ghost.py --check         # list what would sync
  python3 pipeline/publish_ghost.py content/published/001-....md   # one file
"""
import json, re, sys, hmac, hashlib, base64, time, pathlib, sqlite3
import urllib.request, urllib.error

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import keychain as _kc
import db as _db

GHOST_URL = "https://firstfriction.com"
API_VERSION = "v5.0"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36")

# pipeline-label tags on Ghost: every dispatch gets `signal`; dispatches whose
# story_kind is `continue` (a correlation with a prior dispatch) also get
# `correlation`. Created idempotently on first publish.
TAG_SPECS = [
    ("signal", "Pipeline signal label — every first-friction dispatch"),
    ("correlation", "Dispatch continues a prior story (correlator: CONTINUE)"),
    ("digest", "Multi-signal dispatch (correlator: DIGEST)"),
]
_tag_cache = None


def ensure_tags():
    """Return {name: id} for the label tags, creating any that are missing."""
    global _tag_cache
    if _tag_cache is not None:
        return _tag_cache
    _st, d = ghost_request("GET", "/ghost/api/admin/tags/?limit=50&fields=id,name")
    have = {t["name"]: t["id"] for t in d.get("tags", [])}
    ids = {}
    for name, desc in TAG_SPECS:
        if name in have:
            ids[name] = have[name]
        else:
            st, res = ghost_request("POST", "/ghost/api/admin/tags/",
                                    {"tags": [{"name": name, "slug": name,
                                               "description": desc}]})
            if st in (200, 201) and res.get("tags"):
                ids[name] = res["tags"][0]["id"]
            else:
                print(f"[ghost] WARNING: could not create tag '{name}' "
                      f"(HTTP {st})", file=sys.stderr)
    _tag_cache = ids
    return ids


def tags_for(meta):
    """Label tags for a dispatch: signal always; correlation when the
    story continues a prior dispatch (story_kind: continue); digest when
    the dispatch is a multi-signal digest (story_kind: digest)."""
    ids = ensure_tags()
    tags = []
    if "signal" in ids:
        tags.append({"id": ids["signal"]})
    if meta.get("story_kind") == "continue" and "correlation" in ids:
        tags.append({"id": ids["correlation"]})
    if meta.get("story_kind") == "digest" and "digest" in ids:
        tags.append({"id": ids["digest"]})
    return tags


def _b64url(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def make_jwt(key):
    """Mint a 5-minute admin JWT from an `id:secret` integration key."""
    kid, secret = key.split(":", 1)
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT", "kid": kid}
    payload = {"iat": now, "exp": now + 300, "aud": "/admin/"}
    h = _b64url(json.dumps(header, separators=(",", ":")).encode())
    p = _b64url(json.dumps(payload, separators=(",", ":")).encode())
    sig = hmac.new(bytes.fromhex(secret), f"{h}.{p}".encode(),
                   hashlib.sha256).digest()
    return f"{h}.{p}.{_b64url(sig)}"


def ghost_request(method, path, payload=None, key=None):
    """One admin-API call. Retries once with a fresh JWT on INVALID_JWT."""
    key = key or _kc.get("firstfriction-ghost-key", account="ghost")
    if not key:
        sys.exit("no Ghost admin key in keychain "
                 "(service firstfriction-ghost-key, account ghost)")
    body = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(GHOST_URL + path, data=body, method=method)
    req.add_header("Authorization", f"Ghost {make_jwt(key)}")
    req.add_header("Accept-Version", API_VERSION)
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", UA)
    req.add_header("Origin", GHOST_URL)
    req.add_header("Referer", GHOST_URL + "/ghost/")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        err = json.loads(e.read() or b"{}")
        if e.code in (400, 401) and err.get("errors", [{}])[0].get(
                "code") in ("INVALID_JWT", "INVALID_TOKEN"):
            req = urllib.request.Request(GHOST_URL + path, data=body,
                                        method=method)
            req.add_header("Authorization", f"Ghost {make_jwt(key)}")
            req.add_header("Accept-Version", API_VERSION)
            req.add_header("Content-Type", "application/json")
            req.add_header("User-Agent", UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read() or b"{}")
        raise


def load_dispatch(path):
    """Split a dispatch .md into frontmatter, title, html body, sources."""
    text = pathlib.Path(path).read_text()
    meta = {}
    m = re.match(r"^---\n([\s\S]*?)\n---\n", text)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        text = text[m.end():]
    title = next((ln[2:].strip() for ln in text.splitlines()
                  if ln.startswith("# ")), meta.get("dispatch", "untitled"))
    # drop the H1 from the body — it becomes the post title in Ghost
    text = re.sub(r"^# [^\n]*\n", "", text, count=1)
    sources = []
    if "\n## Sources" in text:
        text, src_block = text.split("\n## Sources", 1)
        for sl in src_block.strip().splitlines():
            sm = re.match(r"^(\d+)\.\s+(\S+)\s*$", sl.strip())
            if sm:
                sources.append((sm.group(1), sm.group(2)))
    return meta, title, text.strip(), sources


def inline(s):
    """Inline markdown -> HTML. Same intent as render_site.inline but keeps
    the literal [N] citation markers (they stay plain text; the Sources list
    at the foot carries the URLs)."""
    import html as H
    s = H.escape(s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^\s)]+)\)",
               r'<a href="\2" rel="noopener" target="_blank">\1</a>', s)
    s = re.sub(r"(?:\[\d+\])+", lambda m: m.group(0), s)  # keep [1] literal
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def to_html(text):
    out = []
    for ln in text.split("\n"):
        if ln.startswith("> "):
            body_ln = re.sub(r"^Judgment(?:, not sourced fact)?\s*[:\u2014]\s*",
                             "", ln[2:])
            out.append(f"<blockquote><em>{inline(body_ln)}</em></blockquote>")
        elif ln.startswith("## "):
            out.append(f"<h2>{inline(ln[3:])}</h2>")
        elif ln.strip() == "---":
            out.append("<hr>")
        elif ln.strip():
            out.append(f"<p>{inline(ln)}</p>")
    return "\n".join(out)


def make_excerpt(body_md, max_chars=280):
    """Teaser summary that does NOT duplicate the body's opening.
    Source priority: the judgment blockquote (the dispatch's opinion — a
    natural teaser), else the second body paragraph. Ghost caps
    custom_excerpt at 300 chars; 280 leaves headroom."""
    import html as H

    def clean(s):
        s = re.sub(r"\[\d+\]", "", s)                    # citations
        s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)  # [text](url)
        s = re.sub(r"[*`_]", "", s)
        return H.unescape(s).strip()

    def trim(text):
        sentences = re.split(r"(?<=[.!?])\s+", text)
        out = ""
        for s in sentences:
            if out and len(out) + len(s) + 1 > max_chars:
                break
            out = (out + " " + s).strip()
        # hard cap: Ghost rejects custom_excerpt over 300 chars, and a single
        # long sentence can exceed max_chars on its own
        if len(out) > 300:
            out = out[:297].rstrip() + "..."
        return out or None

    # 1. judgment blockquote — but NOT when it is the body's opening block,
    #    because then the top summary would repeat the first thing readers see
    quote = None
    quote_is_first = False
    for ln in body_md.split("\n"):
        s = ln.strip()
        if not s:
            continue
        if s.startswith("> ") and quote is None:
            quote = re.sub(r"^Judgment(?:, not sourced fact)?\s*[:\u2014]\s*", "", s[2:])
            quote_is_first = not any(
                x.strip() and not x.strip().startswith("> ")
                for x in body_md.split("\n")[:body_md.split("\n").index(ln)])
        elif not s.startswith("> "):
            break
    if quote and not quote_is_first:
        ex = trim(clean(quote))
        if ex:
            return ex
    # 2. body paragraphs — NEVER the opening paragraph (that is what readers
    #    see first; the top summary must not repeat it). Prefer the second
    #    paragraph, else the first non-opening paragraph.
    paras = []
    for ln in body_md.split("\n"):
        s = ln.strip()
        if not s or s.startswith(("#", "---")):
            continue
        if s.startswith("> "):
            continue   # quotes are handled above / rendered as body quotes
        paras.append(s)
    for para in paras[1:2] or paras[:1]:
        ex = trim(clean(para))
        if ex:
            return ex
    return None


def with_sources(html, sources):
    if not sources:
        return html
    out = [html, "<h2>Sources</h2><ol>"]
    for _n, url in sources:
        out.append(f'<li><a href="{url}" rel="noopener" '
                   f'target="_blank">{url}</a></li>')
    out.append("</ol>")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Lexical conversion — Ghost 6 stores post bodies as Lexical JSON and
# SILENTLY DROPS the `html` field on write. All content must go as `lexical`.
# ---------------------------------------------------------------------------

def _text_node(text, bold=False, italic=False, code=False, sup=False):
    """Lexical text node. Ghost 6 format bitflags (probed live):
    1=bold 2=italic 8=code 64=superscript (32 renders as <sub>!)."""
    node = {"text": text, "type": "text", "version": 1}
    fmt = 0
    if bold:
        fmt |= 1
    if italic:
        fmt |= 2
    if code:
        fmt |= 8
    if sup:
        fmt |= 64
    if fmt:
        node["format"] = fmt
    return node


def _link_node(children, url, rel="noopener"):
    """Lexical link node. Ghost 6 ONLY renders links whose target text is
    nested in `children` — a flat text+url link renders as an empty <a>."""
    return {"text": "", "type": "link", "version": 1, "url": url,
            "rel": rel, "children": children}


def _inline_nodes(s, src_map=None):
    """Parse inline markdown into a flat list of text/link nodes.
    Handles [text](url), **bold**, *italic*, `code`, bare urls, and [n]
    citations (which become superscript links to the source URL)."""
    src_map = src_map or {}
    nodes = []
    pos = 0
    pat = re.compile(
        r"\[([^\]]+)\]\((https?://[^\s)]+)\)"   # [text](url)
        r"|\*\*([^*]+)\*\*"                      # **bold**
        r"|\*([^*]+)\*"                          # *italic*
        r"|`([^`]+)`"                            # `code`
        r"|(https?://[^\s)]+)"                   # bare url
        r"|(\[(\d+)\])"                          # [n] citation
    )
    for m in pat.finditer(s):
        if m.start() > pos:
            nodes.append(_text_node(s[pos:m.start()]))
        if m.group(1):  # [text](url)
            nodes.append(_link_node([_text_node(m.group(1))], m.group(2)))
        elif m.group(3) is not None:  # bold
            nodes.append(_text_node(m.group(3), bold=True))
        elif m.group(4) is not None:  # italic
            nodes.append(_text_node(m.group(4), italic=True))
        elif m.group(5) is not None:  # code
            nodes.append(_text_node(m.group(5), code=True))
        elif m.group(6):  # bare url
            nodes.append(_link_node([_text_node(m.group(6))], m.group(6)))
        elif m.group(7):  # [n] citation -> sup link to the source URL
            n = m.group(8)
            url = src_map.get(n)
            if url:
                nodes.append(_link_node(
                    [_text_node(f"[{n}]", sup=True)], url))
            else:
                nodes.append(_text_node(m.group(7)))
        pos = m.end()
    if pos < len(s):
        nodes.append(_text_node(s[pos:]))
    return nodes or [_text_node("")]


def _para(children, tag="paragraph"):
    return {"children": children, "direction": "ltr", "format": 0,
            "indent": 1, "type": tag, "version": 1,
            "textFormat": 0, "textStyle": ""}


def _quote_node(children):
    """Ghost 6 lexical quote: type 'quote' with quoteType/quoteAttribute,
    rendered with the theme's blockquote styling (left rule + indentation),
    visually distinct from body paragraphs."""
    return {"children": children, "direction": "ltr", "format": 0,
            "indent": 1, "type": "quote", "version": 1,
            "quoteType": "regular", "quoteAttribute": "",
            "textFormat": 0, "textStyle": ""}


def to_lexical(text, sources=None):
    """Dispatch markdown body -> Ghost Lexical JSON (string)."""
    src_map = {n: url for n, url in (sources or [])}
    children = []
    for ln in text.split("\n"):
        if ln.startswith("> "):
            body = re.sub(r"^Judgment(?:, not sourced fact)?\s*[:\u2014]\s*", "", ln[2:])
            children.append(_quote_node(_inline_nodes(body, src_map)))
        elif ln.startswith("## "):
            children.append(_para(_inline_nodes(ln[3:], src_map), tag="heading"))
            children[-1]["tag"] = "h2"
        elif ln.strip() == "---":
            children.append({"children": [], "direction": None, "format": 0,
                             "indent": 1, "type": "horizontalrule",
                             "version": 1})
        elif ln.strip():
            children.append(_para(_inline_nodes(ln, src_map)))
    if sources:
        head = _para([_text_node("Sources")], tag="heading")
        head["tag"] = "h2"
        head["id"] = "sources"   # heading ids survive Ghost's renderer
        children.append(head)
        for n, url in sources:
            # numbered paragraph; Ghost strips ids off listitems/paragraphs,
            # so citations link straight to the URL instead of #src-N
            children.append(_para([
                _text_node(f"{n}. "),
                _link_node([_text_node(url)], url),
            ]))
    root = {"root": {"children": children, "direction": "ltr", "format": "",
                     "indent": 0, "type": "root", "version": 1}}
    return json.dumps(root)


def story_key_for(path):
    stem = pathlib.Path(path).stem
    m = re.match(r"^(\d+)-(.+)$", stem)
    return (int(m.group(1)), m.group(2)) if m else (None, stem)


def _story_key(path):
    """Canonical story_key string for a dispatch file: zero-padded num-slug,
    matching how release.py writes story_key. Used for both lookup and write
    so the two never diverge."""
    num, slug = story_key_for(path)
    return f"{num:03d}-{slug}" if num is not None else slug


def _all_titles():
    """Titles of every dispatch in content/published/, for collision checks.
    Ghost merges posts that share a title, so two dispatches with the same
    H1 would collapse into one post — detect and disambiguate."""
    root = pathlib.Path(__file__).resolve().parent.parent
    titles = []
    for f in sorted((root / "content" / "published").glob("*.md")):
        try:
            _m, t, _b, _s = load_dispatch(f)
            titles.append(t)
        except Exception:
            continue
    return titles


def unique_title(title, path):
    """Disambiguate a title that collides with another dispatch's: suffix with
    the dispatch number ('... (friction 012)'). Idempotent — a title that
    already carries the suffix is returned unchanged."""
    num, _slug = story_key_for(path)
    if _all_titles().count(title) > 1:
        suffix = f" (friction {num:03d})" if num is not None else ""
        if suffix and not title.endswith(suffix):
            return title + suffix
    return title


def _remote_titles():
    """(title, post_id) pairs for every live Ghost post. The NEW-vs-existing
    gate checks this: a dispatch whose title already exists on Ghost under a
    DIFFERENT post id is a re-publication of the same story (scout miss or
    db desync) — publishing it would duplicate the site."""
    try:
        _st, res = ghost_request(
            "GET", "/ghost/api/admin/posts/?limit=100&fields=id,title")
        return [(p["title"], p["id"]) for p in res.get("posts", [])]
    except Exception as e:
        print(f"[ghost] WARNING: title gate could not fetch posts ({e}); "
              "proceeding without remote check", file=sys.stderr)
        return []


def ghost_post_id(con, key):
    num, slug = story_key_for(key) if isinstance(key, str) else key
    row = con.execute(
        "SELECT ghost_post_id FROM stories WHERE story_key=? "
        "ORDER BY id DESC LIMIT 1",
        ("-".join(str(x) for x in (num, slug)),)).fetchone()
    return row["ghost_post_id"] if row and "ghost_post_id" in row.keys() \
        else None


def _story_key_col(con):
    """stories.ghost_post_id may not exist until db.connect() migration runs;
    this module owns its own idempotent migration so --check works even on a
    fresh db."""
    cols = {r[1] for r in con.execute("PRAGMA table_info(stories)")}
    if "ghost_post_id" not in cols:
        con.execute("ALTER TABLE stories ADD COLUMN ghost_post_id TEXT")
        con.commit()


def publish(path, status="published"):
    meta, title, body_md, sources = load_dispatch(path)
    con = _db.connect()
    _story_key_col(con)
    key = story_key_for(path)
    stem = pathlib.Path(path).stem
    story_key = _story_key(path)
    existing = con.execute(
        "SELECT ghost_post_id FROM stories WHERE story_key=? "
        "ORDER BY id DESC LIMIT 1",
        (story_key,)).fetchone()
    post_id = (existing["ghost_post_id"]
               if existing and "ghost_post_id" in existing.keys() else None)
    # Ghost wants a full ISO datetime; frontmatter carries date only
    date = meta.get("generated") or time.strftime("%Y-%m-%d")
    published_at = f"{date}T12:00:00.000Z"
    # summary for the Ghost homepage/card: first body paragraph (stripped of
    # markdown and citation markers), trimmed to a sentence or two. Ghost only
    # derives `excerpt` automatically when custom_excerpt is null AND the body
    # is lexical; for html-body posts we must set it explicitly.
    excerpt = make_excerpt(body_md)
    # Ghost 6 stores the body as Lexical JSON and silently drops `html` on
    # write — send the converted lexical payload instead.
    payload_post = {
        "title": unique_title(title, path),
        "lexical": to_lexical(body_md, sources),
        "status": status,
        "published_at": published_at,
        "custom_excerpt": excerpt,
        "meta_description": excerpt,
        "tags": tags_for(meta),
    }
    if post_id:
        # Ghost PUT requires updated_at (optimistic concurrency); fetch it first
        _st, cur = ghost_request("GET", f"/ghost/api/admin/posts/{post_id}/?fields=updated_at")
        payload_post["updated_at"] = cur["posts"][0]["updated_at"]
        st, res = ghost_request("PUT", f"/ghost/api/admin/posts/{post_id}/",
                                {"posts": [payload_post]})
        action = "updated"
    else:
        # NEW-vs-existing gate: if this title is already live on Ghost under a
        # different post, this dispatch is a duplicate story (scout mislabel or
        # db drift). Creating it again is how the site got three identical
        # 'permission layer' posts — refuse and log instead.
        remote = _remote_titles()
        clash = [pid for t, pid in remote
                 if t.strip().lower() == payload_post["title"].strip().lower()
                 and pid != post_id]
        if clash:
            print(f"[ghost] SKIP {stem}: title already live on Ghost "
                  f"({', '.join(c[:8] for c in clash)}); story is not new — "
                  "refusing to duplicate. Fix the ledger/dedup, not this.",
                  file=sys.stderr)
            return None
        st, res = ghost_request("POST", "/ghost/api/admin/posts/",
                                {"posts": [payload_post]})
        action = "created"
        post_id = res["posts"][0]["id"]
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    con.execute(
        "UPDATE stories SET ghost_post_id=? WHERE story_key=?",
        (post_id, story_key))
    con.commit()
    url = f"{GHOST_URL}/{res['posts'][0].get('slug', '')}/" if res["posts"] \
        else GHOST_URL
    print(f"[ghost] {action} {stem} -> {url} (status: {status})")
    return post_id


def sync_all(status="published"):
    root = pathlib.Path(__file__).resolve().parent.parent
    published = sorted((root / "content" / "published").glob("*.md"))
    con = _db.connect()
    _story_key_col(con)
    todo = []
    for p in published:
        stem = p.stem
        story_key = _story_key(p)
        row = con.execute(
            "SELECT ghost_post_id FROM stories WHERE story_key=? "
            "ORDER BY id DESC LIMIT 1", (story_key,)).fetchone()
        has_id = row and "ghost_post_id" in row.keys() and row["ghost_post_id"]
        todo.append((p, bool(has_id)))
    return todo


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check = "--check" in sys.argv
    status = "draft" if "--draft" in sys.argv else "published"
    if check:
        todo = sync_all()
        for p, has_id in todo:
            print(f"{'exists' if has_id else 'NEW   '} {p.name}")
        n = sum(1 for _, h in todo if not h)
        print(f"-- {n} to create, {len(todo) - n} to update")
        return
    if args:
        for p in args:
            publish(p, status)
        return
    # default: sync everything in content/published/ (new + drifted)
    todo = sync_all()
    created = updated = 0
    for p, has_id in todo:
        try:
            publish(p, status)
            created, updated = created + (not has_id), updated + has_id
        except urllib.error.HTTPError as e:
            print(f"[ghost] ERROR {p.name}: HTTP {e.code} "
                  f"{e.read().decode()[:200]}", file=sys.stderr)
    print(f"[ghost] done: {created} created, {updated} updated")


if __name__ == "__main__":
    main()
