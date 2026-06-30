#!/usr/bin/env bash
# Copy patched auto-recall + config from the local OpenViking repo into the
# installed Claude Code plugin cache (marketplace installs a frozen copy).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
REPO_PLUGIN="$WORKSPACE_ROOT/OpenViking/examples/claude-code-memory-plugin"
PLUGIN_ID="claude-code-memory-plugin@openviking-plugins-local"
INSTALLED_JSON="${HOME}/.claude/plugins/installed_plugins.json"

if [ ! -d "$REPO_PLUGIN/scripts" ]; then
  echo "Plugin source not found: $REPO_PLUGIN" >&2
  exit 1
fi

if [ ! -f "$INSTALLED_JSON" ]; then
  echo "Plugin not installed. Run enable-plugin.sh first." >&2
  exit 1
fi

PLUGIN_DIR="$(jq -r --arg id "$PLUGIN_ID" '.plugins[$id][0].installPath // empty' "$INSTALLED_JSON")"
if [ -z "$PLUGIN_DIR" ] || [ ! -d "$PLUGIN_DIR" ]; then
  echo "Could not resolve install path for $PLUGIN_ID" >&2
  exit 1
fi

for f in auto-recall.mjs config.mjs; do
  src="$REPO_PLUGIN/scripts/$f"
  dst="$PLUGIN_DIR/scripts/$f"
  if [ ! -f "$src" ]; then
    echo "Missing patch source: $src" >&2
    exit 1
  fi
  cp "$src" "$dst"
  echo "Patched: $dst"
done

echo "Plugin recall patch applied (OPENVIKING_RECALL_USER_RESOURCES support)."
