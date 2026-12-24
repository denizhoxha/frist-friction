#!/usr/bin/env python3
"""publish.py — push an approved dispatch to Buttondown as a draft email.

Reads a reviewed markdown dispatch from content/review/, strips frontmatter,
and creates it as a Buttondown draft via the API. It does NOT send — sending
stays a human action in Buttondown (or via an explicit --send flag), honoring
the human-sign-off principle.

The API key is read from the macOS keychain, never from a file or env var in
the repo.

Usage:
  python3 pipeline/publish.py content/review/001-signals.md           # create draft
  python3 pipeline/publish.py content/review/001-signals.md --send    # create + send
"""
import json, re, sys, pathlib, subprocess, urllib.request

NEWSLETTER_ID = "news_4vj9mmdgab89tan8ewgn1cb36x"
API = "https://api.buttondown.com/v1/emails"
KEYCHAIN = ("security", "find-generic-password", "-a", "buttondown",
            "-s", "firstfriction-api-key", "-w")


def get_key():
    return subprocess.run(KEYCHAIN, capture_output=True, text=True,
                          env={"HOME": "/Users/bluebirddoodle"}).stdout.strip()


def load_dispatch(path):
    text = pathlib.Path(path).read_text()
    # strip YAML frontmatter (Buttondown rejects it)
    meta = {}
    m = re.match(r"^---\n([\s\S]*?)\n---\n", text)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        text = text[m.end():]
    # first # heading is the subject
    subj = ""
    for line in text.splitlines():
        if line.startswith("# "):
            subj = line[2:].strip()
            break
    return meta, subj, text.strip()


def create_email(subject, body, send=False):
    key = get_key()
    payload = {"subject": subject, "body": body}
    req = urllib.request.Request(
        API,
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Token {key}",
                 "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        result = json.loads(r.read())
    if send and result.get("id"):
        # immediate send: POST /emails/{id}/publish with empty body
        pub = urllib.request.Request(
            f"{API}/{result['id']}/publish",
            data=b"{}",
            headers={"Authorization": f"Token {key}",
                     "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(pub, timeout=60) as r:
            result = json.loads(r.read())
    return result


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    send = "--send" in sys.argv
    if not args:
        print("usage: publish.py <dispatch.md> [--send]")
        return 2
    meta, subject, body = load_dispatch(args[0])
    if not subject:
        print("error: no '# ' heading found to use as subject")
        return 1
    # safety: refuse if any paragraph lacks a citation (re-run the gate)
    verify = subprocess.run(
        ["python3", "pipeline/verify_draft.py", args[0]],
        capture_output=True, text=True, env={"HOME": "/Users/bluebirddoodle"})
    if verify.returncode != 0:
        print("REFUSED: dispatch did not pass the grounding gate:")
        print(verify.stdout)
        return 1
    result = create_email(subject, body, send=send)
    print(f"{'SENT' if send else 'DRAFT created'}: {result.get('id')} — {subject}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
