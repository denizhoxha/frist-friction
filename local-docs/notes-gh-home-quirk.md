# Environment quirk: gh auth and HOME in this workspace

**Date learned:** 2026-12-22 (while filing issues #25 and #26 for agent voices)

## The problem

In Unsloth Studio sessions for this repo, the shell's `HOME` is set to the
repo directory (`/Users/bluebirddoodle/Documents/workspace/simcity`), not the
real user home (`/Users/bluebirddoodle`). Consequences:

- `gh auth status` reports "not logged in" even though the user IS logged in —
  gh looks for config under `$HOME` and never finds `~/.config/gh` or the
  keyring entry.
- `security find-generic-password -s github.com` finds nothing for the same reason.
- `cd ~/...` resolves against the wrong home and produces doubled paths like
  `.../simcity/Documents/workspace/simcity/...` (python's open() remapping has
  the same effect).

## The fix

Prefix git/gh commands with the real home:

```bash
export HOME=/Users/bluebirddoodle
gh issue create ...   # works: keyring login for denizhoxha, scopes incl. repo
```

Or per-command: `HOME=/Users/bluebirddoodle gh auth status`.

Verified working: `gh issue create`, `gh issue comment`, `gh issue view` all
succeeded with this override. The keychain entry is
`/Users/bluebirddoodle/Library/Keychains/login.keychain-db`, service
`gh:github.com`, user `denizhoxha`.

## Rules of thumb for this workspace

- Use absolute paths under `/Users/bluebirddoodle/...` instead of `~` when
  the tool's home is remapped.
- Before concluding "no GitHub access", check `HOME=/Users/bluebirddoodle gh
  auth status`.
- The same applies to any CLI that stores credentials under `$HOME`
  (gcloud config, npm, etc.).
