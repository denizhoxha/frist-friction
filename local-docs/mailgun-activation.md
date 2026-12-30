# Mailgun activation procedure — firstfriction.com

How the transactional-mail domain was verified and wired into Ghost, and how to
redo or extend it. Done 2026-12-30.

## What was set up

- **Mailgun domain:** `firstfriction.com` (custom, id `6b354ab3335a558bb0cceff6`),
  added via the API with the account key. State now: **active**, all records valid,
  DKIM **Active**.
- **Ghost mail transport:** the undocumented `mailgun` API transport (not SMTP),
  configured through nconf env vars in `ghost/.env.mailgun` (gitignored), injected
  wholesale into the container via docker-compose `env_file`.

## 1. Add the domain in Mailgun

Dashboard: Send → Sending → Domains → Add new domain.
(API equivalent: `POST /v3/domains` with name + private key. The API key in the
keychain as service `firstfriction-mailgun-key`, account `mailgun`; note the
keychain lookup needs `HOME=/Users/bluebirddoodle`.)

Mailgun then returns the exact DNS records it wants. Do not improvise them —
fetch the authoritative list with:

```
curl -s -u "api:$KEY" https://api.mailgun.net/v3/domains/firstfriction.com
```

For this domain the records were:

| Type  | Host                              | Value                                        |
|-------|-----------------------------------|----------------------------------------------|
| TXT   | `firstfriction.com`               | `v=spf1 include:mailgun.org ~all`            |
| TXT   | `mailo._domainkey.firstfriction.com` | `k=rsa; p=MIGfMA0GCSqGSIb3...IDAQAB` (full key in Mailgun's response) |
| CNAME | `email.firstfriction.com`         | `mailgun.org`                                |
| MX    | `firstfriction.com` (prio 10)     | `mxa.mailgun.org`                            |
| MX    | `firstfriction.com` (prio 10)     | `mxb.mailgun.org`                            |

**Gotcha:** DKIM here is a **TXT record with the key inline**, not the generic
`mailo._domainkey → mailo.mailgun.org` CNAME some guides show. Always use the
records Mailgun actually returned for your domain.

**Gotcha:** `GET /v3/domains/<name>/credentials` returns an empty list while the
domain is unverified — the creation-time record list (or the dashboard's DNS tab)
is the source of truth until verification succeeds.

## 2. Copy the records into Cloudflare

Dashboard (built-in browser works; the account owner session is already logged in):
DNS → Records for `firstfriction.com` → Add record, one at a time.
Older records at the time: only two tunnel CNAMEs (site) — nothing else on the
domain, so adding mail records broke nothing.

Rules that mattered:

- **CNAME must be "DNS only", not "Proxied"** — a proxied CNAME makes Mailgun's
  checker resolve Cloudflare's edge instead of `mailgun.org`, and verification
  fails. MX and TXT records are DNS-only by default.
- Cloudflare appends the zone automatically (entering `email` is enough; typing
  the FQDN also works).
- The Add-record modal can silently no-op: always confirm the record appears in
  the list / the "N of 200" counter afterwards.
- After saving, confirm resolution before verifying:
  `dig +short TXT firstfriction.com`, `dig +short TXT mailo._domainkey.firstfriction.com`,
  `dig +short CNAME email.firstfriction.com`, `dig +short MX firstfriction.com`.

## 3. Verify in Mailgun

Dashboard: the domain's **DNS Records** tab → **Check status** button.
(The old URLs `/app/sending/domains` and `/app/domains` 404 in the new beta
dashboard; domains now live at **`/mg/sending/domains`** → domain → settings
→ DNS Records tab. Nav links are discoverable via the dashboard's link list.)

Within seconds all five rows flip to **Verified** and DKIM to **Active**.
Confirm via API: domain `state` must be `active` and every record `valid: valid`.

The API `POST /v3/domains/<name>/verify` endpoint returned 404 with this key —
the dashboard click is the reliable trigger.

## 4. Wire it into Ghost

`ghost/.env.mailgun` (gitignored, mirrored to the keychain) — full config with
nconf's `__` separator, no `${VAR}` interpolation anywhere (interpolation blanked
the key once and crash-looped Ghost with `Parameter "key" is required`):

```
mail__transport=mailgun
mail__from=First Friction <hello@firstfriction.com>
mail__options__auth__api_key=<key from keychain>
mail__options__auth__domain=firstfriction.com
mail__options__host=api.mailgun.net
```

Recreate the container to pick it up (`docker-compose up -d --force-recreate ghost`;
this Docker has no compose v2 plugin). Ghost boots in ~1.5s with the mailgun
transport resolved (verify: `docker exec ghost env | grep mail__`).

**Gotcha:** `config.production.json` inside the image hardcodes
`"mail": {"transport": "Direct"}`, but the env vars win (env store loads above
file stores in Ghost 6.85's nconf layering) — confirmed by loading
`core/shared/config` in the container: transport resolves to `mailgun`.

## 5. Verify end to end

Send through the container's own mailer, then watch Mailgun:

```
docker exec ghost sh -c '...'   # GhostMailer needs boot context; easier below
```

Easiest real test: POST a magic-link signup (the flow that matters):

```
TOKEN=$(curl -s -c /tmp/c.txt https://firstfriction.com/members/api/integrity-token/)
curl -s -b /tmp/c.txt -X POST https://firstfriction.com/members/api/send-magic-link/ \
  -H 'Content-Type: application/json' \
  -d "{\"email\":\"you@example.com\",\"emailType\":\"subscribe\",\"integrityToken\":\"$TOKEN\"}"
```

A real send takes ~500-600ms and returns 201 with `inboxLinks`. Then check
`GET /v3/firstfriction.com/log` — expect `Accepted` then `Delivered` from
`noreply@firstfriction.com` (Ghost ignores `mail__from` for members mail and
uses its own `noreply@<site-domain>`).

## Troubleshooting notes (what actually went wrong, in order)

1. **Silent 201 with no mail.** `send-magic-link` has two deliberate fake-success
   paths: honeypot filled, and **signin for a non-existent member**
   (enumeration guard). Both return 201 in ~25ms with zero Mailgun events.
   A real send is ~500ms+ and always leaves a Mailgun log entry. Duration +
   Mailgun log together tell you which path fired.
2. **Rate limiter lockout ("Failed to send magic link email").** Ghost's
   spam-prevention `BackoffLimiter` blocks repeated magic-link requests per
   IP+email with escalating waits (minutes, then longer). Counters persist in
   the `rate_limits` table of `ghost.db` — **a container restart does NOT clear
   them**. To unblock someone:
   ```
   docker exec ghost node -e 'const D=require("/var/lib/ghost/current/node_modules/better-sqlite3");
     const db=new D("/var/lib/ghost/content/data/ghost.db");
     db.prepare("DELETE FROM rate_limits WHERE key LIKE 'membersAuth:%'").run();
     db.prepare("DELETE FROM rate_limits WHERE key LIKE 'membersAuthEnumeration:%'").run();'
   ```
   Keys are sha256 salts of ip+email, so delete by prefix, not by value.
   The error surfaces to the user only as "Failed to send magic link email";
   the real cause is in `docker logs ghost` (`TooManyRequestsError`, 429).
3. **Sandbox vs verified domain.** Until the custom domain was active, mail went
   from the sandbox domain and only reached verified recipients. Sandbox logs and
   custom-domain logs are separate — check both when hunting a message.
4. **Bounce diagnosis:** `GET /v3/<domain>/log` shows Google's 550 responses
   (e.g. nonexistent recipient) — useful to separate "Ghost didn't send" from
   "recipient rejected".

## Credentials map

| Secret | Where |
|---|---|
| Mailgun API key | keychain service `firstfriction-mailgun-key`, account `mailgun` (needs `HOME=/Users/bluebirddoodle`); mirrored in `ghost/.env.mailgun` |
| Ghost Admin integration key | keychain service `firstfriction-ghost-key`, account `ghost` |

Repo is **public** — nothing above goes into a commit; `.env.mailgun` is gitignored.
