#!/usr/bin/env bash
# Fix OpenViking hooks for Claude Code when:
#   1) ${CLAUDE_PLUGIN_ROOT} is not expanded, or
#   2) the marketplace path contains spaces (e.g. "OV Test") and breaks plugin hooks.
#
# Uses the legacy install path:
#   - absolute, quoted hook commands in ~/.claude/settings.json
#   - MCP registered via `claude mcp add`
#   - plugin disabled to avoid duplicate broken plugin hooks
set -euo pipefail

PLUGIN_ID="claude-code-memory-plugin@openviking-plugins-local"
INSTALLED_JSON="${HOME}/.claude/plugins/installed_plugins.json"
SETTINGS="${HOME}/.claude/settings.json"
OVCLI="${OPENVIKING_CLI_CONFIG_FILE:-$HOME/.openviking/ovcli.conf}"

if [ ! -f "$INSTALLED_JSON" ]; then
  echo "Plugin not installed. Run: bash multi-agents/scripts/enable-plugin.sh" >&2
  exit 1
fi

PLUGIN_DIR="$(jq -r --arg id "$PLUGIN_ID" '.plugins[$id][0].installPath // empty' "$INSTALLED_JSON")"
if [ -z "$PLUGIN_DIR" ] || [ ! -d "$PLUGIN_DIR" ]; then
  echo "Could not resolve install path for $PLUGIN_ID" >&2
  exit 1
fi

HOOKS_SRC="$PLUGIN_DIR/hooks/hooks.json"
if [ ! -f "$HOOKS_SRC" ]; then
  echo "Hooks file not found: $HOOKS_SRC" >&2
  exit 1
fi

mkdir -p "${HOME}/.claude"
[ -f "$SETTINGS" ] || echo '{}' > "$SETTINGS"

TS="$(date +%Y%m%d-%H%M%S)"
cp -p "$SETTINGS" "$SETTINGS.bak.$TS"

TMP_H="$(mktemp "${TMPDIR:-/tmp}/ov-hooks.XXXXXX")"
TMP_S="$(mktemp "${TMPDIR:-/tmp}/ov-settings.XXXXXX")"

# Expand ${CLAUDE_PLUGIN_ROOT} and quote node script paths for shell safety.
jq --arg root "$PLUGIN_DIR" '
  walk(
    if type == "string" and test("^node ") then
      (gsub("\\$\\{CLAUDE_PLUGIN_ROOT\\}"; $root)
       | capture("^node (?<path>.+)$").path
       | "node \"\(.)\"")
    elif type == "string" then
      gsub("\\$\\{CLAUDE_PLUGIN_ROOT\\}"; $root)
    else .
    end
  )
' "$HOOKS_SRC" > "$TMP_H"

jq --slurpfile h "$TMP_H" \
  --arg plugin "$PLUGIN_ID" \
  '.hooks = ((.hooks // {}) * $h[0].hooks)
   | .enabledPlugins = ((.enabledPlugins // {}) + {($plugin): false})' \
  "$SETTINGS" > "$TMP_S"

mv "$TMP_S" "$SETTINGS"
rm -f "$TMP_H"

# Register MCP at user scope (legacy path — works without the plugin loader).
if command -v claude >/dev/null 2>&1; then
  claude mcp remove openviking -s user >/dev/null 2>&1 || true
  claude mcp add --scope user --transport http openviking \
    '${OPENVIKING_URL:-http://127.0.0.1:1933}/mcp' \
    --header 'Authorization: Bearer ${OPENVIKING_API_KEY:-}' \
    --header 'X-OpenViking-Account: ${OPENVIKING_ACCOUNT:-}' \
    --header 'X-OpenViking-User: ${OPENVIKING_USER:-}' \
    && echo "MCP: openviking registered (user scope)" \
    || echo "Warning: claude mcp add failed — run manually if MCP tools are missing" >&2
fi

echo "Fixed OpenViking hooks in $SETTINGS"
echo "Plugin root: $PLUGIN_DIR"
echo "Plugin disabled in enabledPlugins (hooks now come from settings.json only)"
echo "Backup: $SETTINGS.bak.$TS"
echo ""
echo "Restart Claude Code in the agent terminal."
