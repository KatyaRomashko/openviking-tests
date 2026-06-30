#!/usr/bin/env python3
"""Wait for OpenViking semantic queue to finish L0/L1 generation."""

from __future__ import annotations

import argparse
import os
import sys
import time

import openviking as ov

DEFAULT_URL = os.environ.get("OPENVIKING_URL", "http://127.0.0.1:1933")
DEFAULT_TIMEOUT = int(os.environ.get("OPENVIKING_TIMEOUT_SEC", "1800"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    args = parser.parse_args()

    client = ov.SyncHTTPClient(url=args.url, timeout=60)
    try:
        client.initialize()
        print(f"Waiting up to {args.timeout}s for semantic processing...")
        status = client.wait_processed(timeout=args.timeout)
        print(f"Done: {status}")
        return 0
    except Exception as exc:
        print(f"Still processing or timed out: {exc}")
        return 1
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
