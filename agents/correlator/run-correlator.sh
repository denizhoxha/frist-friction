#!/bin/bash
# run-correlator.sh — spin off the first-friction-correlator pi agent.
#
# Usage:
#   ./run-correlator.sh                 run the default task (print mode, exits)
#   ./run-correlator.sh "custom ask"   run an arbitrary prompt instead
#   ./run-correlator.sh --chat         interactive TUI session
#
# Config layout:
#   - Model registry: ~/.pi/agent/models.json (single source of truth),
#     read through a symlink in .pi/ — never modified by this agent.
#   - .pi/settings.json + .pi/extensions/ stay agent-local.
#   - Steering: extensions/steering.ts fetches the first-friction-correlator brief from
#     Unsloth Studio at session start (personas remain the source of truth).
#     Deep research itself stays in Unsloth (research-runs).
#   - Conversation logs persist in ./sessions/ (this agent folder).
set -euo pipefail
export HOME="${HOME:-/Users/bluebirddoodle}"
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
AGENT_DIR="$HERE/.pi"
SESSION_DIR="$HERE/sessions"
PERM_EXT="$AGENT_DIR/extensions/permissions.ts"
STEER_EXT="$AGENT_DIR/extensions/steering.ts"

if [[ ! -e "$AGENT_DIR/models.json" ]]; then
  ln -sf "$HOME/.pi/agent/models.json" "$AGENT_DIR/models.json"
fi

cd "$REPO"

if [[ "${1:-}" == "--chat" ]]; then
  shift
  exec pi --agent-dir "$AGENT_DIR" \
         --session-dir "$SESSION_DIR" \
         -e "$PERM_EXT" -e "$STEER_EXT" \
         --name first-friction-correlator "$@"
fi

PROMPT="${1:-Begin. Read agents/correlator/SYSTEM.md and follow it.}"
exec pi --agent-dir "$AGENT_DIR" \
        --session-dir "$SESSION_DIR" \
        -e "$PERM_EXT" -e "$STEER_EXT" \
        --name first-friction-correlator \
        --print "$PROMPT"
