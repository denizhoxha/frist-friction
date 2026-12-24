#!/usr/bin/env python3
"""keychain.py — reliable macOS keychain reads for first-friction.

Why this exists: `security find-generic-password` can trigger an ACL prompt
(what the user kept having to cancel) when the calling process isn't a
trusted app for the item, and the user keychain search list can be empty in
headless sessions. Pattern that works without prompts:

  1. point the user search list at the login keychain (same process), then
  2. look the item up by service+account with -w.

Both secrets live in ~/Library/Keychains/login.keychain-db, stored with -A
(allow all applications) so no ACL prompt can ever appear again.
"""
import os, subprocess

# absolute, never expanduser(): in headless sessions HOME may point at the
# project dir, which would resolve to a nonexistent keychain path
LOGIN_KEYCHAIN = "/Users/bluebirddoodle/Library/Keychains/login.keychain-db"
HOME = "/Users/bluebirddoodle"


def _env():
    return {**os.environ, "HOME": HOME}


def get(service, account="buttondown"):
    """Return the secret string, or "" if unavailable (never raises)."""
    env = _env()
    try:
        subprocess.run(
            ("security", "list-keychains", "-d", "user", "-s",
             LOGIN_KEYCHAIN, "/Library/Keychains/System.keychain"),
            capture_output=True, text=True, env=env, timeout=10)
        r = subprocess.run(
            ("security", "find-generic-password", "-a", account,
             "-s", service, "-w"),
            capture_output=True, text=True, env=env, timeout=10)
        if r.returncode == 0:
            return r.stdout.strip()
    except Exception:
        pass
    return ""
