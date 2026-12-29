#!/bin/bash
# first-friction cycle — thin shim over pipeline/run_cycle.py.
#   usage: cycle.sh [free|paid]     (default: free)
# The real orchestration lives in run_cycle.py (explicit state machine,
# structured event trail in data/cycle-events.jsonl). This shim exists so
# the launchd plist and muscle-memory invocations keep working.
set -u
export HOME=/Users/bluebirddoodle
export PATH=/opt/homebrew/bin:/usr/bin:/bin
cd /Users/bluebirddoodle/Documents/workspace/first-friction/first-friction
exec /opt/homebrew/bin/python3 pipeline/run_cycle.py "${1:-free}"
