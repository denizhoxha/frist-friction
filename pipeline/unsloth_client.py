#!/usr/bin/env python3
"""unsloth_client.py — thin client for the local Unsloth Studio API.

Used by research.py for the persona-driven pipeline stages. Everything
lives on localhost:8888; the API key comes from the macOS keychain
(firstfriction-unsloth-key, account firstfriction) and never touches the repo.

The model is the EXTERNAL Splash provider the Unsloth UI uses — the client
never loads a local GGUF.
"""
import json, os, time, uuid, urllib.request, urllib.error, pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import keychain as kc

BASE = "http://localhost:8888"
# the external provider registered in Unsloth (Settings -> Connections);
# same model the UI chat uses. Provider id is install-specific: if the
# provider is re-added, re-read it from GET /api/providers/ and update this.
EXT_MODEL = "external::01dfb556980a4abb::Duckets%2FQwen4-35B-A3B-Splash-8bit"
PERSONA_SCOUT = "first-friction-scout"
PERSONA_CORRELATOR = "first-friction-correlator"
PERSONA_EDITOR = "first-friction-editor"
PERSONA_WRITER = "first-friction-writer"
PERSONA_CORRELATIONS_WRITER = "first-friction-correlations-writer"

# the First Friction project in Unsloth Studio — control room for the
# pipeline; research threads are bound to it so runs are visible there
PROJECT_ID = "7564431b-bcb2-47db-9259-30b334905406"


class UnslothError(RuntimeError):
    pass


def _key():
    k = kc.get("firstfriction-unsloth-key", account="firstfriction")
    if not k:
        raise UnslothError(
            "no Unsloth API key in keychain (service firstfriction-unsloth-key, "
            "account firstfriction). Create one in Unsloth Settings -> API and "
            "store it with: security add-generic-password -U -A -a firstfriction "
            "-s firstfriction-unsloth-key -w <key> ~/Library/Keychains/login.keychain-db")
    return k


def call(method, path, body=None, timeout=120):
    """One API call. Returns (status, parsed_json_or_text)."""
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {_key()}",
                 "Content-Type": "application/json"},
        method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read() or b"{}"
            return r.status, json.loads(raw)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "ignore")[:600]


PERSONA_DIR = pathlib.Path(__file__).resolve().parent.parent / "agents" / "_personas"


def persona_description(name):
    """Persona briefs live in the repo: agents/_personas/<name>.md is the
    single source of truth (edited in git, versioned, reviewed in
    agents/PERSONA-NOTES.md). The old Unsloth-hosted copies were removed
    2026-12-31; this function no longer calls the Studio API for personas.
    Fails loudly when the md is missing — a persona must never be
    improvised."""
    path = PERSONA_DIR / f"{name}.md"
    if not path.exists():
        raise UnslothError(f"persona brief missing: {path} — restore it "
                           "from git or recreate the file; personas are "
                           "local md files now, not Unsloth-hosted")
    return path.read_text()


def ensure_thread(thread_id, title):
    """Create-or-touch a chat thread bound to the external model and the
    First Friction project. createdAt must be epoch MILLISECONDS (ISO
    strings 422)."""
    now_ms = int(time.time() * 1000)
    st, _ = call("POST", "/api/chat/threads", {
        "id": thread_id, "modelType": "base", "createdAt": now_ms,
        "title": title, "modelId": EXT_MODEL, "projectId": PROJECT_ID})
    if st not in (200, 201):
        raise UnslothError(f"thread {thread_id}: {st} {_}")


def add_message(thread_id, role, content):
    mid = str(uuid.uuid4())
    st, _ = call("PUT", f"/api/chat/threads/{thread_id}/messages", {
        "messages": [{"id": mid, "threadId": thread_id, "role": role,
                      "content": content,
                      "createdAt": int(time.time() * 1000)}],
        "pruneMissing": False})
    if st != 200:
        raise UnslothError(f"add message: {st} {_}")
    return mid


def chat(system, user, max_tokens=8192, temperature=0.4):
    """One-shot chat completion through the studio API (external model).

    The external Splash model reasons regardless of enable_thinking:false,
    so max_tokens must cover reasoning + answer; the judge runs with a
    larger budget (see draft.py). Returns the answer content only."""
    st, data = call("POST", "/v1/chat/completions", {
        "model": EXT_MODEL,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "max_tokens": max_tokens, "temperature": temperature,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False}},
        timeout=900)
    if st != 200:
        raise UnslothError(f"chat completion {st}: {data}")
    choice = (data.get("choices") or [{}])[0]
    content = (choice.get("message", {}).get("content") or "").strip()
    # Belt-and-braces: the provider ignores enable_thinking:false, so a
    # budget-starved call comes back empty with finish_reason 'length'.
    # Retry ONCE at double the budget instead of returning '' (which the
    # callers read as 'malformed' and the cycle publishes nothing).
    if not content and choice.get("finish_reason") == "length":
        st, data = call("POST", "/v1/chat/completions", {
            "model": EXT_MODEL,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
            "max_tokens": max_tokens * 2, "temperature": temperature,
            "stream": False,
            "chat_template_kwargs": {"enable_thinking": False}},
            timeout=900)
        if st == 200 and isinstance(data, dict):
            choice = (data.get("choices") or [{}])[0]
            content = (choice.get("message", {}).get("content") or "").strip()
    return content


def research_run(question, instructions, thread_id, user_message_id,
                 budgets=None, website_policy=None):
    """Start a deep-research run. Returns (status, run_dict_or_error).
    stopWhenUnattended MUST be False — True cancels the run when no UI
    session is watching."""
    body = {"threadId": thread_id, "userMessageId": user_message_id,
            "question": question, "instructions": instructions,
            "stopWhenUnattended": False}
    if budgets:
        body["budgets"] = budgets
    if website_policy:
        body["websitePolicy"] = website_policy
    return call("POST", "/api/chat/research-runs", body)


def research_status(run_id):
    return call("GET", f"/api/chat/research-runs/{run_id}")


def research_approve(run_id, plan_revision, plan_hash):
    return call("POST", f"/api/chat/research-runs/{run_id}/approve",
                {"planRevision": plan_revision, "planHash": plan_hash})


def research_cancel(run_id):
    return call("POST", f"/api/chat/research-runs/{run_id}/cancel")


def thread_text(thread_id):
    """Longest assistant text in a thread. The research run's `report` field
    can be truncated at the model output limit while the thread message holds
    the full composed report — this recovers it."""
    st, data = call("GET", f"/api/chat/threads/{thread_id}/messages")
    if st != 200 or not isinstance(data, dict):
        return ""
    best = ""
    for m in data.get("messages") or []:
        if m.get("role") != "assistant":
            continue
        content = m.get("content")
        if isinstance(content, str):
            if len(content) > len(best):
                best = content
        elif isinstance(content, list):
            for part in content:
                if isinstance(part, dict) and part.get("type") == "text":
                    t = part.get("text") or ""
                    if len(t) > len(best):
                        best = t
    return best
