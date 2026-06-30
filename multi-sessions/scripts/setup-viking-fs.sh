#!/usr/bin/env bash
# Initialize viking://user/resources/ layout for the personal assistant demo.
# Does not pre-populate any content — empty directories only.
set -euo pipefail

RESOURCES="viking://user/resources"

ov mkdir "$RESOURCES" \
  --description "Personal assistant project files, docs, and work artifacts" \
  2>/dev/null || true

for subdir in projects notes docs decisions; do
  ov mkdir "$RESOURCES/$subdir" \
    --description "Personal assistant: $subdir" \
    2>/dev/null || true
done

echo "User resource namespace ready (empty):"
ov tree "$RESOURCES" -L 2

echo ""
echo "Memories namespace (auto-managed by plugin):"
ov tree viking://user/memories -L 2
