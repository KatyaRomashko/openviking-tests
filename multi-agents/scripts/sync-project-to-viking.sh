#!/usr/bin/env bash
# Optional: seed or repair local project files -> Viking (not used in normal agent flow).
# Agents publish via MCP write; use this only for initial demo seed or recovery.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$SCRIPT_DIR/../project"
VIKING_ROOT="viking://resources/project"

if ! command -v ov >/dev/null 2>&1; then
  echo "ov CLI not found on PATH" >&2
  exit 1
fi

if ! ov health >/dev/null 2>&1; then
  echo "OpenViking server is not reachable. Start it with:" >&2
  echo "  openviking-server --config ~/.openviking/ov.conf" >&2
  exit 1
fi

bash "$SCRIPT_DIR/setup-viking-fs.sh" >/dev/null

is_viking_dir() {
  local uri="$1"
  ov stat "$uri" 2>/dev/null | grep -q 'isDir[[:space:]]*true'
}

viking_exists() {
  local uri="$1"
  ov stat "$uri" >/dev/null 2>&1
}

sync_file() {
  local local_path="$1"
  local rel="${local_path#"$PROJECT_DIR"/}"
  local uri="$VIKING_ROOT/$rel"

  if [ ! -s "$local_path" ]; then
    return 0
  fi

  if is_viking_dir "$uri"; then
    echo "  replace dir -> file: $uri"
    ov rm "$uri" --recursive --wait >/dev/null 2>&1 || ov rm "$uri" --recursive >/dev/null
  fi

  if viking_exists "$uri"; then
    ov write "$uri" --from-file "$local_path" --mode replace --wait >/dev/null
    echo "  updated: $uri"
  else
    ov write "$uri" --from-file "$local_path" --mode create --wait >/dev/null
    echo "  created: $uri"
  fi
}

echo "Syncing $PROJECT_DIR -> $VIKING_ROOT"

while IFS= read -r -d '' file; do
  case "$file" in
    */__pycache__/*|*/.git/*|*/.gitkeep) continue ;;
  esac
  sync_file "$file"
done < <(find "$PROJECT_DIR" -type f ! -name '.gitkeep' -print0)

echo "Sync complete."
