#!/bin/bash
# first-friction 2-hour cycle: collect -> draft -> verify -> queue for review.
# Runs unattended; never publishes. Drafts land in content/review/ for Deniz.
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

# 3. verify every draft; passing -> review queue, failing -> quarantine
mkdir -p content/review content/quarantine
for d in content/drafts/*.md; do
  [ -e "$d" ] || continue
  if /opt/homebrew/bin/python3 pipeline/verify_draft.py "$d" >> "$LOG" 2>&1; then
    mv "$d" "content/review/$(basename "$d")" >> "$LOG" 2>&1
  else
    mv "$d" "content/quarantine/$(basename "$d")" >> "$LOG" 2>&1
    echo "[cycle] QUARANTINED (no receipts): $d" >> "$LOG"
  fi
done

# 4. render the review queue to the site (staged, not published — Deniz approves)
/opt/homebrew/bin/python3 pipeline/render_site.py >> "$LOG" 2>&1
echo "[cycle] done $(date -u +%FT%TZ)" >> "$LOG"
