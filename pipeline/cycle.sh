#!/bin/bash
# first-friction 2-hour cycle: collect -> draft -> verify -> publish to SITE.
# Site publishing is automatic; newsletters are separate (human sign-off, publish.py).
set -u
export HOME=/Users/bluebirddoodle
export PATH=/opt/homebrew/bin:/usr/bin:/bin
cd /Users/bluebirddoodle/Documents/workspace/first-friction/first-friction

LOG=data/cycle.log
echo "=== cycle $(date -u +%FT%TZ) ===" >> "$LOG"

# 1. collect fresh signals
/opt/homebrew/bin/python3 pipeline/collect.py >> "$LOG" 2>&1

# 2. auto-draft (one draft per day per theme; skip if today's already drafted)
TODAY=$(date -u +%F)
if ! ls content/drafts/${TODAY}-*.md content/review/${TODAY}-*.md >/dev/null 2>&1; then
  /opt/homebrew/bin/python3 pipeline/draft.py >> "$LOG" 2>&1
fi

# 3. verify every draft; passing -> straight to published (site), failing -> quarantine
#    Site publishing is automatic every 2h; the grounding gate is the only
#    barrier. Newsletters are a SEPARATE channel: nothing goes to Buttondown
#    from here — Deniz sends those by hand (publish.py --send is human-only).
mkdir -p content/published content/quarantine
for d in content/drafts/*.md; do
  [ -e "$d" ] || continue
  if /opt/homebrew/bin/python3 pipeline/verify_draft.py "$d" >> "$LOG" 2>&1; then
    mv "$d" "content/published/$(basename "$d")" >> "$LOG" 2>&1
  else
    mv "$d" "content/quarantine/$(basename "$d")" >> "$LOG" 2>&1
    echo "[cycle] QUARANTINED (no receipts): $d" >> "$LOG"
  fi
done

# 4. render published dispatches to the site (automatic, every cycle)
/opt/homebrew/bin/python3 pipeline/render_site.py >> "$LOG" 2>&1
echo "[cycle] done $(date -u +%FT%TZ)" >> "$LOG"
