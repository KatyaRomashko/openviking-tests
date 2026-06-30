#!/usr/bin/env bash
# Launch a named Claude Code agent with shared OpenViking memory.
set -euo pipefail

AGENT="${1:-}"
if [ -z "$AGENT" ]; then
  echo "Usage: $0 <code-review|documentation|test-generation>" >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AGENT_DIR="$SCRIPT_DIR/../agents/$AGENT"
WORKSPACE_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
REPO_DIR="${OPENVIKING_REPO_DIR:-$WORKSPACE_ROOT/OpenViking}"
WRAPPER="$REPO_DIR/examples/claude-code-memory-plugin/setup-helper/wrapper.sh"

if [ ! -d "$AGENT_DIR" ]; then
  echo "Unknown agent: $AGENT (expected directory $AGENT_DIR)" >&2
  exit 1
fi

if [ -f "$WRAPPER" ]; then
  # shellcheck disable=SC1090
  . "$WRAPPER"
fi

export OPENVIKING_MEMORY_ENABLED=1
# Shared structured memory: same user, no peer filter.
unset OPENVIKING_PEER_ID OPENVIKING_ACTOR_PEER 2>/dev/null || true

cd "$AGENT_DIR"
echo "Starting $AGENT agent (shared memory, viking://resources/project/)"
exec claude
