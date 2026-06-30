#!/usr/bin/env python3
"""Demonstrate L0 → L1 → L2 tiered loading with token budget comparison.

Scenario: legal team reviews a 1000-page MSA. Instead of loading full text (~100K tokens),
the agent loads L0 headers to pick sections, L1 summaries for relevant sections, and L2
only for critical clauses (~10K tokens total).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

import openviking as ov

ROOT = Path(__file__).resolve().parents[1]
STATE_FILE = ROOT / ".state" / "ingest.json"
CONTRACT_DIR = ROOT / "data" / "contract"
DEFAULT_URL = os.environ.get("OPENVIKING_URL", "http://127.0.0.1:1933")
DEFAULT_TIMEOUT = int(os.environ.get("OPENVIKING_TIMEOUT_SEC", "120"))

# Demo query: liability cap review (Article 8 is the critical section)
DEMO_QUERY = "What is the liability cap and are confidentiality breaches excluded?"


def estimate_tokens(text: str) -> int:
    return max(0, len(text) // 4)


@dataclass
class TierReport:
    layer: str
    description: str
    uris_loaded: list[str] = field(default_factory=list)
    chars: int = 0

    @property
    def tokens(self) -> int:
        return estimate_tokens("x" * self.chars) if self.chars else 0


def load_root_uri() -> str:
    if not STATE_FILE.exists():
        print(f"Missing ingest state. Run: npm run demo:ingest")
        sys.exit(1)
    return json.loads(STATE_FILE.read_text(encoding="utf-8"))["root_uri"]


def collect_l2_size(client: ov.SyncHTTPClient, root_uri: str) -> tuple[int, list[str]]:
    """Measure total L2 volume (naive approach: read everything)."""
    total_chars = 0
    uris: list[str] = []
    glob_result = client.glob(pattern="**/*.md", uri=root_uri)
    matches = glob_result.get("matches", []) if isinstance(glob_result, dict) else []
    for uri in matches:
        if uri.endswith((".abstract.md", ".overview.md")):
            continue
        try:
            content = client.read(uri)
            total_chars += len(content)
            uris.append(uri)
        except Exception:
            continue
    return total_chars, uris


def run_offline_tiered_review(contract_dir: Path, query: str) -> tuple[list[TierReport], list[dict], list[str]]:
    """Offline demo using local files when OpenViking L0/L1 are still processing."""
    reports: list[TierReport] = []
    section_hits: list[dict] = []
    l2_uris: list[str] = []

    manifest = json.loads((contract_dir / "manifest.json").read_text(encoding="utf-8"))
    keywords = [w.lower() for w in query.replace("?", "").split() if len(w) > 3]

    # L0: simulate section abstracts from article titles
    l0 = TierReport("L0", "Section headers from manifest (simulated ~100 tokens each)")
    cover = (contract_dir / "00-cover-and-toc.md").read_text(encoding="utf-8")
    l0.chars += len(cover[:400])
    l0.uris_loaded.append("local://00-cover-and-toc.md")

    for article in manifest["articles"]:
        abstract = f"Article {article['id']}: {article['title']} — {article['clause_count']} clauses."
        score = sum(1 for kw in keywords if kw in article["title"].lower()) / max(len(keywords), 1)
        section_hits.append(
            {
                "uri": f"local://{article['directory']}/",
                "score": round(0.3 + score * 0.6, 4),
                "abstract": abstract,
                "level": 0,
            }
        )
        l0.chars += len(abstract)
        l0.uris_loaded.append(article["directory"])
    section_hits.sort(key=lambda h: h["score"], reverse=True)
    reports.append(l0)

    # L1: read article index.md for top 3
    l1 = TierReport("L1", "Section summaries (index.md) for shortlisted articles")
    for hit in section_hits[:3]:
        article_dir = contract_dir / hit["uri"].replace("local://", "").rstrip("/")
        index_path = article_dir / "index.md"
        if index_path.exists():
            overview = index_path.read_text(encoding="utf-8")
            l1.chars += len(overview)
            l1.uris_loaded.append(str(index_path))
    reports.append(l1)

    # L2: read matching clause files
    l2 = TierReport("L2", "Full clause text for critical pages only")
    critical_keywords = tuple(keywords) + ("liability", "cap", "confidential", "breach", "gdpr", "terminat")
    for hit in section_hits[:5]:
        article_dir = contract_dir / hit["uri"].replace("local://", "").rstrip("/")
        if not article_dir.is_dir():
            continue
        for clause_file in sorted(article_dir.glob("*.md")):
            if clause_file.name == "index.md":
                continue
            name = clause_file.stem.lower()
            if any(kw in name for kw in critical_keywords):
                content = clause_file.read_text(encoding="utf-8")
                l2.chars += len(content)
                l2.uris_loaded.append(str(clause_file))
                l2_uris.append(str(clause_file.relative_to(contract_dir)))
            if len(l2_uris) >= 2:
                break
        if len(l2_uris) >= 2:
            break
    reports.append(l2)
    return reports, section_hits, l2_uris


def run_tiered_review(
    client: ov.SyncHTTPClient,
    root_uri: str,
    query: str,
) -> tuple[list[TierReport], list[dict], list[str]]:
    reports: list[TierReport] = []
    l2_uris: list[str] = []

    # --- L0: document-level abstract + section abstracts via find ---
    l0 = TierReport("L0", "Document headers & section abstracts (~100 tokens each)")
    root_abstract = client.abstract(root_uri)
    l0.chars += len(root_abstract)
    l0.uris_loaded.append(root_uri)

    find_result = client.find(query, target_uri=root_uri, limit=8)
    section_hits: list[dict] = []
    for bucket in ("resources", "memories", "skills"):
        items = getattr(find_result, bucket, None) or []
        for item in items:
            section_hits.append(
                {
                    "uri": item.uri,
                    "score": round(item.score, 4),
                    "abstract": (item.abstract or "")[:200],
                    "level": getattr(item, "level", None),
                }
            )
            abstract_text = item.abstract or ""
            l0.chars += len(abstract_text)
            l0.uris_loaded.append(item.uri)

    reports.append(l0)

    # --- L1: overview for top 3 relevant article directories ---
    l1 = TierReport("L1", "Section summaries for shortlisted articles (~2k tokens each)")
    article_dirs: list[str] = []
    for hit in section_hits[:5]:
        uri = hit["uri"]
        # Walk up to article directory (parent of clause file)
        parts = uri.rstrip("/").split("/")
        if len(parts) >= 2:
            article_uri = "/".join(parts[:-1])
        else:
            article_uri = uri
        if article_uri not in article_dirs:
            article_dirs.append(article_uri)

    for article_uri in article_dirs[:3]:
        try:
            overview = client.overview(article_uri)
            l1.chars += len(overview)
            l1.uris_loaded.append(article_uri)
        except Exception:
            continue

    reports.append(l1)

    # --- L2: full text for 1-2 critical clauses only ---
    l2 = TierReport("L2", "Full clause text for critical pages only")
    critical_keywords = ("liability", "cap", "confidential", "breach", "indemnif")
    for hit in section_hits:
        uri = hit["uri"]
        name = uri.lower()
        if any(kw in name for kw in critical_keywords) or any(
            kw in (hit.get("abstract") or "").lower() for kw in critical_keywords
        ):
            try:
                content = client.read(uri)
                l2.chars += len(content)
                l2.uris_loaded.append(uri)
                l2_uris.append(uri)
            except Exception:
                continue
        if len(l2_uris) >= 2:
            break

    reports.append(l2)
    return reports, section_hits, l2_uris


def print_report(
    query: str,
    naive_chars: int,
    naive_file_count: int,
    tiered_reports: list[TierReport],
    section_hits: list[dict],
    l2_uris: list[str],
) -> None:
    tiered_tokens = sum(r.tokens for r in tiered_reports)
    naive_tokens = estimate_tokens("x" * naive_chars)

    print("=" * 72)
    print("OpenViking L0/L1/L2 — Legal Contract Review Demo")
    print("=" * 72)
    print()
    print(f"Query: {query}")
    print()
    print("── Naive approach (load entire contract as L2) ──")
    print(f"  Files read:     {naive_file_count}")
    print(f"  Characters:     {naive_chars:,}")
    print(f"  Est. tokens:    {naive_tokens:,}")
    print()
    print("── Tiered approach (L0 → L1 → L2) ──")
    for report in tiered_reports:
        print(f"  [{report.layer}] {report.description}")
        print(f"       URIs touched: {len(report.uris_loaded)}")
        print(f"       Characters:   {report.chars:,}")
        print(f"       Est. tokens:  {report.tokens:,}")
    print()
    print(f"  TOTAL tiered tokens: {tiered_tokens:,}")
    if naive_tokens > 0:
        savings = 100 * (1 - tiered_tokens / naive_tokens)
        print(f"  Token reduction:     {savings:.1f}% ({naive_tokens:,} → {tiered_tokens:,})")
    print()
    print("── Top L0 hits (section abstracts) ──")
    for i, hit in enumerate(section_hits[:5], 1):
        print(f"  {i}. [{hit['score']}] {hit['uri']}")
        print(f"     {hit['abstract'][:120]}...")
    print()
    print("── L2 clauses loaded (critical pages only) ──")
    for uri in l2_uris:
        print(f"  • {uri}")
    print()
    print("=" * 72)


def main() -> int:
    parser = argparse.ArgumentParser(description="L0/L1/L2 tiered loading demo")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    parser.add_argument("--query", default=DEMO_QUERY)
    parser.add_argument("--offline", action="store_true", help="Use local files (no L0/L1 server required)")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()

    if args.offline or not STATE_FILE.exists():
        if not CONTRACT_DIR.exists():
            print("Contract missing. Run: npm run demo:generate")
            return 1
        naive_chars = sum(
            len(p.read_text(encoding="utf-8"))
            for p in CONTRACT_DIR.rglob("*.md")
            if not p.name.startswith(".")
        )
        naive_uris = [str(p) for p in CONTRACT_DIR.rglob("*.md")]
        tiered_reports, section_hits, l2_uris = run_offline_tiered_review(CONTRACT_DIR, args.query)
        if args.as_json:
            payload = {
                "mode": "offline",
                "query": args.query,
                "naive": {"files": len(naive_uris), "chars": naive_chars, "tokens": naive_chars // 4},
                "tiered": [
                    {"layer": r.layer, "uris": len(r.uris_loaded), "chars": r.chars, "tokens": r.chars // 4}
                    for r in tiered_reports
                ],
                "tiered_total_tokens": sum(r.chars // 4 for r in tiered_reports),
                "l2_uris": l2_uris,
                "top_hits": section_hits[:5],
            }
            print(json.dumps(payload, indent=2))
        else:
            print_report(args.query, naive_chars, len(naive_uris), tiered_reports, section_hits, l2_uris)
            print("(offline mode — L0/L1 simulated from local manifest; use live mode after ingestion completes)")
        return 0

    root_uri = load_root_uri()
    client = ov.SyncHTTPClient(url=args.url, timeout=args.timeout)
    try:
        client.initialize()
        naive_chars, naive_uris = collect_l2_size(client, root_uri)
        tiered_reports, section_hits, l2_uris = run_tiered_review(client, root_uri, args.query)

        if args.as_json:
            payload = {
                "query": args.query,
                "root_uri": root_uri,
                "naive": {
                    "files": len(naive_uris),
                    "chars": naive_chars,
                    "tokens": estimate_tokens("x" * naive_chars),
                },
                "tiered": [
                    {
                        "layer": r.layer,
                        "uris": len(r.uris_loaded),
                        "chars": r.chars,
                        "tokens": r.tokens,
                    }
                    for r in tiered_reports
                ],
                "tiered_total_tokens": sum(r.tokens for r in tiered_reports),
                "l2_uris": l2_uris,
                "top_hits": section_hits[:5],
            }
            print(json.dumps(payload, indent=2))
        else:
            print_report(args.query, naive_chars, len(naive_uris), tiered_reports, section_hits, l2_uris)
        return 0
    except Exception as exc:
        print(f"Error: {exc}")
        return 1
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
