#!/usr/bin/env bash
# Create the shared viking://resources/project/ tree (idempotent).
set -euo pipefail

ROOT="viking://resources/project"

ov mkdir "$ROOT" \
  --description "Shared project filesystem for code-review, documentation, and test-generation agents" \
  2>/dev/null || true

ov mkdir "$ROOT/reviews" \
  --description "Code review findings written by the code-review agent" \
  2>/dev/null || true

ov mkdir "$ROOT/docs" \
  --description "Documentation maintained by the documentation agent" \
  2>/dev/null || true

ov mkdir "$ROOT/tests" \
  --description "Generated tests from the test-generation agent" \
  2>/dev/null || true

echo "Shared filesystem ready:"
ov tree "$ROOT" -L 2
