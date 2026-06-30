#!/usr/bin/env bash
# Seed demo project into viking://resources/project/ (idempotent).
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec bash "$SCRIPT_DIR/sync-project-to-viking.sh"
