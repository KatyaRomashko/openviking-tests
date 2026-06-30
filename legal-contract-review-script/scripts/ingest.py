#!/usr/bin/env python3
"""Ingest the synthetic MSA into OpenViking and wait for L0/L1 generation."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import openviking as ov

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_DIR = ROOT / "data" / "contract"
STATE_FILE = ROOT / ".state" / "ingest.json"
DEFAULT_URL = os.environ.get("OPENVIKING_URL", "http://127.0.0.1:1933")
DEFAULT_TIMEOUT = int(os.environ.get("OPENVIKING_TIMEOUT_SEC", "900"))


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {}


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def wait_until_abstract(client: ov.SyncHTTPClient, uri: str, timeout: int) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            abstract = client.abstract(uri)
            if abstract and abstract.strip():
                return True
        except Exception:
            pass
        time.sleep(5)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest legal contract demo into OpenViking")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    parser.add_argument("--force", action="store_true", help="Re-ingest even if state exists")
    args = parser.parse_args()

    if not CONTRACT_DIR.exists():
        print("Contract corpus missing. Run: npm run demo:generate")
        return 1

    state = load_state()
    if state.get("root_uri") and not args.force:
        print(f"Already ingested: {state['root_uri']}")
        print(f"Use --force to re-ingest. State: {STATE_FILE}")
        return 0

    client = ov.SyncHTTPClient(url=args.url, timeout=args.timeout)
    try:
        client.initialize()
        if not client.is_healthy():
            print(f"OpenViking server not healthy at {args.url}")
            print("Start it with: npm run demo:server")
            return 1

        print(f"Ingesting {CONTRACT_DIR} (this may take several minutes with local Ollama)...")
        result = client.add_resource(path=str(CONTRACT_DIR), wait=False)
        root_uri = result["root_uri"]
        print(f"Root URI: {root_uri}")

        print("Waiting for semantic processing (L0/L1 generation)...")
        try:
            status = client.wait_processed(timeout=args.timeout)
            print(f"  Queue status: {status}")
        except Exception as exc:
            print(f"  wait_processed timed out or failed: {exc}")
            print("  Files are ingested; L0/L1 may still be generating in the background.")
            print("  Re-run: npm run demo:wait  — or proceed with: npm run demo:tiered -- --offline")

        ready = wait_until_abstract(client, root_uri, min(args.timeout, 300))
        if not ready:
            print("Warning: root abstract not ready yet; L0/L1 may still be generating.")

        manifest = json.loads((CONTRACT_DIR / "manifest.json").read_text(encoding="utf-8"))
        state = {
            "root_uri": root_uri,
            "contract_path": str(CONTRACT_DIR),
            "document_id": manifest.get("document_id"),
            "estimated_tokens_l2_full": manifest.get("estimated_tokens_l2_full"),
            "ingested_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        save_state(state)

        print("\nIngestion complete.")
        print(f"  Root URI: {root_uri}")
        print(f"  State file: {STATE_FILE}")
        print("\nNext: npm run demo:tiered")
        return 0
    except Exception as exc:
        print(f"Error: {exc}")
        return 1
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
