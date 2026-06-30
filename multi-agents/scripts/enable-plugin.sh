#!/usr/bin/env bash
# Enable the OpenViking Claude Code memory plugin for this workspace.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
REPO_DIR="${OPENVIKING_REPO_DIR:-$WORKSPACE_ROOT/OpenViking}"
PLUGIN_DIR="$REPO_DIR/examples/claude-code-memory-plugin"
MARKER_BEGIN='# >>> openviking claude-code memory plugin >>>'
MARKER_END='# <<< openviking claude-code memory plugin <<<'

if [ ! -d "$PLUGIN_DIR" ]; then
  echo "OpenViking repo not found at $REPO_DIR" >&2
  exit 1
fi

# Ensure ovcli.conf exists so hooks activate
OVCLI="${OPENVIKING_CLI_CONFIG_FILE:-$HOME/.openviking/ovcli.conf}"
mkdir -p "$(dirname "$OVCLI")"
if [ ! -f "$OVCLI" ]; then
  cat > "$OVCLI" <<'EOF'
{
  "url": "http://127.0.0.1:1933",
  "timeout": 60.0
}
EOF
  echo "Created $OVCLI"
fi

# Install / refresh plugin from local repo
if command -v claude >/dev/null 2>&1; then
  (cd "$REPO_DIR" && claude plugin marketplace add "$REPO_DIR/examples" 2>/dev/null || \
    claude plugin marketplace update openviking-plugins-local 2>/dev/null || true)
  if claude plugin list 2>/dev/null | grep -qF 'claude-code-memory-plugin@openviking-plugins-local'; then
    (cd "$REPO_DIR" && claude plugin update claude-code-memory-plugin@openviking-plugins-local) || true
  else
    (cd "$REPO_DIR" && claude plugin install claude-code-memory-plugin@openviking-plugins-local)
  fi
  claude plugin enable claude-code-memory-plugin@openviking-plugins-local 2>/dev/null || true
  echo "Plugin: claude-code-memory-plugin@openviking-plugins-local installed"
  # Plugin hooks break when the repo path contains spaces (e.g. 'OV Test').
  # Apply legacy hook + MCP wiring immediately after install.
  bash "$SCRIPT_DIR/fix-plugin-hooks.sh"
else
  echo "Warning: claude CLI not found — install Claude Code 2.0+ first" >&2
fi

# Add shell wrapper (idempotent)
detect_rc() {
  if [ -n "${ZSH_VERSION:-}" ] || [ "$(basename "${SHELL:-}")" = "zsh" ]; then
    echo "$HOME/.zshrc"
  else
    echo "$HOME/.bashrc"
  fi
}

RC="$(detect_rc)"
WRAPPER_BLOCK="${MARKER_BEGIN}
# Injected by multi-agents/scripts/enable-plugin.sh — sources OpenViking creds at claude launch.
_ov_wrapper=\"$PLUGIN_DIR/setup-helper/wrapper.sh\"
[ -f \"\$_ov_wrapper\" ] && . \"\$_ov_wrapper\"
${MARKER_END}"

if [ -f "$RC" ] && grep -qF "$MARKER_BEGIN" "$RC"; then
  echo "Wrapper already present in $RC"
else
  printf '\n%s\n' "$WRAPPER_BLOCK" >> "$RC"
  echo "Added OpenViking wrapper to $RC — run: source $RC"
fi

echo ""
echo "Next steps:"
echo "  source $RC"
echo "  type claude    # should print: claude is a shell function"
echo "  bash multi-agents/scripts/setup-viking-fs.sh"
echo "  bash multi-agents/scripts/fix-plugin-hooks.sh   # if SessionStart hook errors appear"
