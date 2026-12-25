#!/bin/bash
# first-friction cycle — ONE invocation = one pipeline pass.
#   usage: cycle.sh [free|paid]     (default: free)
# free pass: collect -> research -> draft (free writer) -> gate -> site
# paid pass: research with the Correlations brief -> draft --tier paid -> gate -> site
# Research is the story gate: no hardcoded themes; no story -> nothing ships.
set -u
export HOME=/Users/bluebirddoodle
export PATH=/opt/homebrew/bin:/usr/bin:/bin
cd /Users/bluebirddoodle/Documents/workspace/first-friction/first-friction

TIER="${1:-free}"
PY=/opt/homebrew/bin/python3
LOG=data/cycle.log
echo "=== cycle($TIER) $(date -u +%FT%TZ) ===" >> "$LOG"

# 1. collect fresh signals (both tiers harvest; the paid pass reuses the pool)
$PY pipeline/collect.py >> "$LOG" 2>&1

# 2. research gate. free: standard brief. paid: Correlations brief —
#    macro dot-connecting across the AI space, not a follow-up to recent news.
if [ "$TIER" = "paid" ]; then
  $PY pipeline/research.py --tier paid >> "$LOG" 2>&1
else
  $PY pipeline/research.py >> "$LOG" 2>&1
fi

# 3. draft ONLY if research produced a story verdict; quiet no-op otherwise
if [ "$TIER" = "paid" ]; then
  $PY pipeline/draft.py --tier paid --verdict data/research-latest.json >> "$LOG" 2>&1
else
  $PY pipeline/draft.py --tier free >> "$LOG" 2>&1
fi

# 3b. record dispatched stories in the ledger (now SQLite-backed)
if ls content/drafts/*.md >/dev/null 2>&1; then
  $PY pipeline/ledger_update.py >> "$LOG" 2>&1
fi

# 4. verify every draft; passing -> published (site), failing -> quarantine
mkdir -p content/published content/quarantine
for d in content/drafts/*.md; do
  [ -e "$d" ] || continue
  if $PY pipeline/verify_draft.py "$d" >> "$LOG" 2>&1; then
    mv "$d" "content/published/$(basename "$d")" >> "$LOG" 2>&1
  else
    mv "$d" "content/quarantine/$(basename "$d")" >> "$LOG" 2>&1
    echo "[cycle] QUARANTINED (no receipts): $d" >> "$LOG"
  fi
done

# 5. render published dispatches to the site
$PY pipeline/render_site.py >> "$LOG" 2>&1
echo "[cycle($TIER)] done $(date -u +%FT%TZ)" >> "$LOG"
