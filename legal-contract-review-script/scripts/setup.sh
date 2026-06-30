#!/usr/bin/env bash
# One-time / refresh setup for the legal contract review demo.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
DEMO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VENV="${ROOT}/.venv"
OV_CONF="${ROOT}/.openviking/ov.conf"

echo "==> OpenViking Legal Contract Review — Setup"

if [[ -f "${VENV}/bin/activate" ]]; then
  # shellcheck disable=SC1091
  source "${VENV}/bin/activate"
fi

# 1. Generate contract corpus
echo "==> Generating synthetic MSA corpus (quick scale)..."
python3 "${DEMO_ROOT}/data/generate_contract.py" --scale quick

# 2. Ensure OpenViking server config
if [[ ! -f "${OV_CONF}" ]]; then
  echo "Missing ${OV_CONF}. Copy from OpenViking/examples/ov.conf.example" >&2
  exit 1
fi

# 3. Check server health
if ! curl -sf "http://127.0.0.1:1933/api/v1/system/status" >/dev/null 2>&1; then
  echo "==> OpenViking server not running. Start in another terminal:"
  echo "    npm run demo:server"
  echo ""
  echo "Then re-run: npm run demo:setup"
  exit 1
fi

# 4. Ingest contract
echo "==> Ingesting contract into OpenViking..."
python3 "${DEMO_ROOT}/scripts/ingest.py"

# 5. Install skill into OpenViking (optional)
if command -v ov >/dev/null 2>&1; then
  echo "==> Installing legal-contract-review skill..."
  ov add-skill "${DEMO_ROOT}/skill/legal-contract-review" --wait 2>/dev/null || \
    echo "    (Skill install skipped — may already exist)"
fi

echo ""
echo "Setup complete."
echo "  Tiered loading demo:  npm run demo:tiered"
echo "  Sample queries:       demo/legal-contract-review-script/queries/sample-queries.json"
