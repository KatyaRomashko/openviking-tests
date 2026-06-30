#!/usr/bin/env bash
# Enable OpenViking memory plugin and apply the user/resources recall patch.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

# Reuse multi-agents plugin install (wrapper, ovcli.conf, marketplace).
bash "$WORKSPACE_ROOT/multi-agents/scripts/enable-plugin.sh"

# Sync recall patch into the installed plugin cache.
bash "$SCRIPT_DIR/sync-plugin-patch.sh"

echo ""
echo "Personal assistant plugin ready."
echo "Next: bash multi-sessions/scripts/setup-viking-fs.sh"
