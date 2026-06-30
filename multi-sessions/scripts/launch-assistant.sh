#!/usr/bin/env bash
# Launch the personal AI assistant with OpenViking memory (memories + resources).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ASSISTANT_DIR="$SCRIPT_DIR/.."
WORKSPACE_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
REPO_DIR="${OPENVIKING_REPO_DIR:-$WORKSPACE_ROOT/OpenViking}"
WRAPPER="$REPO_DIR/examples/claude-code-memory-plugin/setup-helper/wrapper.sh"

if [ -f "$WRAPPER" ]; then
  # shellcheck disable=SC1090
  . "$WRAPPER"
fi

# Ensure recall patch is applied to the installed plugin cache.
bash "$SCRIPT_DIR/sync-plugin-patch.sh" >/dev/null 2>&1 || true

export OPENVIKING_MEMORY_ENABLED=1
export OPENVIKING_RECALL_USER_RESOURCES=1
export OPENVIKING_RECALL_LIMIT=8
export OPENVIKING_RECALL_TOKEN_BUDGET=3000
# Shared user memory — no peer isolation for this demo.
unset OPENVIKING_PEER_ID OPENVIKING_ACTOR_PEER 2>/dev/null || true

cd "$ASSISTANT_DIR"
echo "Starting personal AI assistant"
echo "  memories:   viking://user/memories/"
echo "  resources:  viking://user/resources/"
echo "  auto-recall: memories + skills + user resources"
exec claude
