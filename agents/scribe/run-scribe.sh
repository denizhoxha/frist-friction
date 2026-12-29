#!/bin/bash
# run-scribe.sh — spin off the Scribe agent (first-friction source-registry coder).
#
# Usage:
#   ./run-scribe.sh                 run the task from SYSTEM.md (print mode, exits)
#   ./run-scribe.sh "custom ask"   run an arbitrary prompt instead
#   ./run-scribe.sh --chat         interactive TUI session
#
# Config layout:
#   - Model registry: ~/.pi/agent/models.json (Deniz's, never modified by this agent).
#   - .pi/settings.json + .pi/extensions/permissions.ts stay agent-local.
#   - Conversation logs persist in ./sessions/ (this agent folder).
set -euo pipefail
export HOME="${HOME:-/Users/bluebirddoodle}"
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"          # first-friction repo root
AGENT_DIR="$HERE/.pi"
SESSION_DIR="$HERE/sessions"
PERM_EXT="$AGENT_DIR/extensions/permissions.ts"

cd "$REPO"

if [[ "${1:-}" == "--chat" ]]; then
  shift
  exec pi --agent-dir "$AGENT_DIR" \
         --session-dir "$SESSION_DIR" \
         -e "$PERM_EXT" \
         --name scribe "$@"
fi

PROMPT="${1:-Begin. Read agents/scribe/SYSTEM.md and execute all three tasks.}"
exec pi --agent-dir "$AGENT_DIR" \
        --session-dir "$SESSION_DIR" \
        -e "$PERM_EXT" \
        --name scribe \
        --print "$PROMPT"
