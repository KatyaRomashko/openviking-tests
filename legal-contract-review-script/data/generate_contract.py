#!/usr/bin/env python3
"""Generate a synthetic enterprise MSA corpus for the L0/L1/L2 legal review demo.

The corpus is structured as ~20 articles (directories) with clause files inside each.
Total volume targets ~1,000 printed pages (~400K words) when generated with --scale full.
Use --scale demo (default) for a faster ~50-page equivalent suitable for local Ollama.
"""

from __future__ import annotations

import argparse
import json
import textwrap
from pathlib import Path

DEMO_ROOT = Path(__file__).resolve().parent / "contract"

ARTICLES: list[dict[str, str | list[str]]] = [
    {
        "id": "01",
        "title": "Definitions and Interpretation",
        "clauses": [
            (
                "1.1 Definitions",
                "“Affiliate” means any entity controlling, controlled by, or under common control "
                "with a Party. “Confidential Information” means non-public information disclosed "
                "in connection with this Agreement. “Deliverables” means all work product "
                "expressly identified in a Statement of Work.",
            ),
            (
                "1.2 Order of Precedence",
                "In the event of conflict, the following order of precedence applies: (i) executed "
                "Statement of Work; (ii) this Master Services Agreement; (iii) schedules and exhibits; "
                "(iv) vendor standard terms unless expressly rejected in writing by Customer.",
            ),
        ],
    },
    {
        "id": "02",
        "title": "Services and Scope of Work",
        "clauses": [
            (
                "2.1 Service Description",
                "Vendor shall provide managed cloud infrastructure, application hosting, and "
                "24×7 operational support as described in each Statement of Work. Out-of-scope "
                "requests require a written change order signed by both Parties.",
            ),
            (
                "2.2 Service Levels",
                "Vendor commits to 99.95% monthly uptime for production environments. Scheduled "
                "maintenance windows are excluded when Customer receives at least 72 hours notice.",
            ),
            (
                "2.3 Subcontractors",
                "Vendor may engage approved subcontractors listed in Schedule C. Vendor remains "
                "fully responsible for subcontractor performance and compliance with data protection "
                "obligations.",
            ),
        ],
    },
    {
        "id": "03",
        "title": "Fees, Invoicing, and Payment",
        "clauses": [
            (
                "3.1 Fees",
                "Customer shall pay the fees set forth in Schedule B. Usage-based charges are "
                "billed monthly in arrears based on metered consumption reported by Vendor systems.",
            ),
            (
                "3.2 Late Payment",
                "Undisputed invoices not paid within thirty (30) days accrue interest at 1.5% per "
                "month or the maximum rate permitted by law, whichever is lower. Vendor may suspend "
                "Services after fifteen (15) days written notice of non-payment.",
            ),
            (
                "3.3 Audit Rights for Fees",
                "Customer may audit Vendor billing records once per calendar year upon thirty (30) "
                "days notice, limited to fees paid in the prior twelve (12) months.",
            ),
        ],
    },
    {
        "id": "04",
        "title": "Intellectual Property",
        "clauses": [
            (
                "4.1 Background IP",
                "Each Party retains all right, title, and interest in its pre-existing intellectual "
                "property. No license to Background IP is granted except as expressly stated herein.",
            ),
            (
                "4.2 Work Product",
                "Upon full payment, Customer receives a perpetual, worldwide, royalty-free license "
                "to use Deliverables for internal business purposes. Custom code developed solely "
                "for Customer is assigned to Customer upon acceptance.",
            ),
            (
                "4.3 Open Source",
                "Vendor shall not incorporate copyleft open-source components into Deliverables "
                "without Customer’s prior written approval and disclosure in the bill of materials.",
            ),
        ],
    },
    {
        "id": "05",
        "title": "Confidentiality",
        "clauses": [
            (
                "5.1 Non-Disclosure",
                "Each Party shall protect the other Party’s Confidential Information using at least "
                "the same degree of care it uses for its own confidential information, but no less "
                "than reasonable care.",
            ),
            (
                "5.2 Compelled Disclosure",
                "A receiving Party may disclose Confidential Information when required by law, "
                "provided it gives prompt notice (where legally permitted) and cooperates on "
                "protective measures.",
            ),
        ],
    },
    {
        "id": "06",
        "title": "Data Protection and Privacy",
        "clauses": [
            (
                "6.1 GDPR Compliance",
                "Vendor acts as a processor for Customer Personal Data. Vendor shall process data "
                "only on documented instructions, implement Article 32 security measures, and "
                "assist with data subject requests within ten (10) business days.",
            ),
            (
                "6.2 Data Residency",
                "Production Customer data shall reside in EU/EEA data centers unless Customer "
                "approves transfer mechanisms (SCCs or adequacy decision) in writing.",
            ),
            (
                "6.3 Breach Notification",
                "Vendor shall notify Customer of any personal data breach without undue delay and "
                "in any event within forty-eight (48) hours of becoming aware.",
            ),
        ],
    },
    {
        "id": "07",
        "title": "Warranties and Disclaimers",
        "clauses": [
            (
                "7.1 Performance Warranty",
                "Vendor warrants that Services will materially conform to the applicable SOW for "
                "ninety (90) days from acceptance. Exclusive remedy is re-performance or refund of "
                "fees paid for the non-conforming Service.",
            ),
            (
                "7.2 Disclaimer",
                "EXCEPT AS EXPRESSLY SET FORTH HEREIN, SERVICES AND DELIVERABLES ARE PROVIDED "
                "“AS IS” WITHOUT WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, "
                "OR NON-INFRINGEMENT.",
            ),
        ],
    },
    {
        "id": "08",
        "title": "Limitation of Liability and Indemnification",
        "clauses": [
            (
                "8.1 Liability Cap",
                "EXCEPT FOR EXCLUDED CLAIMS, EACH PARTY’S AGGREGATE LIABILITY SHALL NOT EXCEED "
                "THE GREATER OF (A) FEES PAID IN THE TWELVE (12) MONTHS PRECEDING THE CLAIM OR "
                "(B) USD $2,000,000.",
            ),
            (
                "8.2 Excluded Claims",
                "The liability cap does not apply to: (i) breach of confidentiality; (ii) "
                "indemnification obligations; (iii) gross negligence or willful misconduct; "
                "(iv) violation of data protection law.",
            ),
            (
                "8.3 IP Indemnity",
                "Vendor shall defend Customer against third-party claims alleging Deliverables "
                "infringe intellectual property, subject to prompt notice and cooperation.",
            ),
        ],
    },
    {
        "id": "09",
        "title": "Term, Renewal, and Termination",
        "clauses": [
            (
                "9.1 Initial Term",
                "This Agreement commences on the Effective Date and continues for three (3) years "
                "unless earlier terminated in accordance with this Article.",
            ),
            (
                "9.2 Termination for Convenience",
                "Customer may terminate for convenience upon ninety (90) days written notice. "
                "Early termination fees equal six (6) months of recurring fees for affected Services.",
            ),
            (
                "9.3 Termination for Cause",
                "Either Party may terminate for material breach not cured within thirty (30) days "
                "of written notice. Vendor shall provide transition assistance for up to sixty (60) "
                "days at then-current rates.",
            ),
        ],
    },
    {
        "id": "10",
        "title": "Force Majeure",
        "clauses": [
            (
                "10.1 Events",
                "Neither Party is liable for delay or failure due to events beyond reasonable control, "
                "including natural disasters, war, labor disputes, or widespread internet outages, "
                "provided the affected Party uses commercially reasonable efforts to resume performance.",
            ),
        ],
    },
    {
        "id": "11",
        "title": "Insurance",
        "clauses": [
            (
                "11.1 Coverage",
                "Vendor shall maintain commercial general liability ($5M), cyber liability ($10M), "
                "and professional liability ($5M) insurance throughout the Term and for two (2) years "
                "thereafter for claims-made policies.",
            ),
        ],
    },
    {
        "id": "12",
        "title": "Audit and Compliance",
        "clauses": [
            (
                "12.1 Security Audits",
                "Customer may conduct one (1) security audit per year or accept Vendor’s SOC 2 Type II "
                "report in lieu of onsite audit. Findings rated Critical must be remediated within "
                "thirty (30) days.",
            ),
        ],
    },
    {
        "id": "13",
        "title": "Non-Solicitation",
        "clauses": [
            (
                "13.1 Employees",
                "During the Term and for twelve (12) months thereafter, neither Party shall solicit "
                "for employment any employee of the other Party who was materially involved in the "
                "Services, except via general public advertisements.",
            ),
        ],
    },
    {
        "id": "14",
        "title": "Assignment and Change of Control",
        "clauses": [
            (
                "14.1 Assignment",
                "Neither Party may assign this Agreement without the other Party’s consent, except "
                "to an Affiliate or in connection with a merger where the assignee assumes all "
                "obligations. Customer may terminate without penalty if Vendor undergoes change of "
                "control to a direct competitor listed in Schedule D.",
            ),
        ],
    },
    {
        "id": "15",
        "title": "Dispute Resolution",
        "clauses": [
            (
                "15.1 Escalation",
                "Disputes shall first be escalated to executive sponsors for good-faith negotiation "
                "within fifteen (15) business days.",
            ),
            (
                "15.2 Arbitration",
                "Unresolved disputes shall be finally settled by ICC arbitration in London under "
                "English law. The tribunal shall consist of three (3) arbitrators. Prevailing Party "
                "recovers reasonable attorneys’ fees.",
            ),
        ],
    },
    {
        "id": "16",
        "title": "Governing Law",
        "clauses": [
            (
                "16.1 Choice of Law",
                "This Agreement is governed by the laws of England and Wales, excluding conflict-of-law "
                "principles. The UN Convention on Contracts for the International Sale of Goods does "
                "not apply.",
            ),
        ],
    },
    {
        "id": "17",
        "title": "Notices",
        "clauses": [
            (
                "17.1 Form",
                "Notices must be in writing and delivered by certified mail or email to the addresses "
                "in Schedule A. Email notice is effective upon confirmed receipt.",
            ),
        ],
    },
    {
        "id": "18",
        "title": "Schedules and Exhibits",
        "clauses": [
            (
                "18.1 Incorporated Terms",
                "Schedules A (Notices), B (Fees), C (Approved Subcontractors), and D (Competitors) "
                "are incorporated by reference.",
            ),
        ],
    },
    {
        "id": "19",
        "title": "Export Control and Sanctions",
        "clauses": [
            (
                "19.1 Compliance",
                "Each Party shall comply with applicable export control and sanctions laws, including "
                "U.S. EAR, ITAR, and EU restrictive measures. Customer shall not use Services in "
                "embargoed jurisdictions.",
            ),
        ],
    },
    {
        "id": "20",
        "title": "Miscellaneous",
        "clauses": [
            (
                "20.1 Entire Agreement",
                "This Agreement constitutes the entire agreement and supersedes prior negotiations. "
                "Amendments must be in writing signed by both Parties.",
            ),
            (
                "20.2 Severability",
                "If any provision is unenforceable, the remainder remains in effect and the Parties "
                "shall replace the invalid provision with an enforceable term that best reflects intent.",
            ),
        ],
    },
]

BOILERPLATE_PARAGRAPHS = [
    (
        "The Parties acknowledge that time is of the essence with respect to performance obligations "
        "expressly identified as time-sensitive in an applicable Statement of Work."
    ),
    (
        "Except as otherwise provided, all references to days mean calendar days unless expressly "
        "stated as business days. Business days exclude Saturdays, Sundays, and public holidays "
        "in the jurisdiction of the receiving Party."
    ),
    (
        "No waiver of any provision shall be deemed a continuing waiver or a waiver of any other "
        "provision. Failure to enforce any right shall not constitute a waiver of future enforcement."
    ),
    (
        "Headings are for convenience only and do not affect interpretation. Words importing the "
        "singular include the plural and vice versa. “Including” means “including without limitation.”"
    ),
    (
        "Each Party represents that it has full corporate power and authority to enter into this "
        "Agreement and that execution has been duly authorized by all necessary corporate action."
    ),
]


def estimate_tokens(text: str) -> int:
    """Rough token estimate (Latin ~0.25 chars per token)."""
    return max(1, len(text) // 4)


def filler_block(repeat: int) -> str:
    blocks: list[str] = []
    for i in range(repeat):
        para = BOILERPLATE_PARAGRAPHS[i % len(BOILERPLATE_PARAGRAPHS)]
        blocks.append(
            textwrap.fill(
                f"[Boilerplate page {i + 1}] {para} "
                "This paragraph simulates standard enterprise contract language that would appear "
                "on a printed page of a lengthy master services agreement and is intentionally "
                "verbose to model real-world document volume for token budgeting exercises.",
                width=88,
            )
        )
    return "\n\n".join(blocks)


def write_article(article: dict, out_dir: Path, filler_repeat: int) -> dict:
    article_dir = out_dir / f"article-{article['id']}-{slugify(str(article['title']))}"
    article_dir.mkdir(parents=True, exist_ok=True)
    clause_files: list[str] = []
    total_chars = 0

    for clause_title, clause_body in article["clauses"]:
        filename = f"{slugify(clause_title)}.md"
        path = article_dir / filename
        content = (
            f"# {article['title']}\n\n"
            f"## {clause_title}\n\n"
            f"{clause_body}\n\n"
            f"### Standard Provisions\n\n"
            f"{filler_block(filler_repeat)}\n"
        )
        path.write_text(content, encoding="utf-8")
        clause_files.append(filename)
        total_chars += len(content)

    index = (
        f"# Article {article['id']}: {article['title']}\n\n"
        f"This article contains {len(clause_files)} operative clauses plus standard boilerplate.\n\n"
        "## Clauses\n\n"
        + "\n".join(f"- [{name}]({name})" for name in clause_files)
        + "\n"
    )
    (article_dir / "index.md").write_text(index, encoding="utf-8")
    total_chars += len(index)

    return {
        "id": article["id"],
        "title": article["title"],
        "directory": article_dir.name,
        "clause_count": len(clause_files),
        "chars": total_chars,
        "estimated_pages": round(total_chars / 3000, 1),
    }


def slugify(value: str) -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else "-" for ch in value)
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned.strip("-")[:60]


def build_contract(out_dir: Path, scale: str) -> dict:
    if scale == "quick":
        articles = ARTICLES[:8]
        filler_repeat = 2
        target_pages = 15
    elif scale == "demo":
        articles = ARTICLES
        filler_repeat = 8
        target_pages = 50
    else:
        articles = ARTICLES
        filler_repeat = 120
        target_pages = 1000

    out_dir.mkdir(parents=True, exist_ok=True)

    meta = {
        "document": "Acme Corp ↔ Nordvik Cloud — Master Services Agreement",
        "document_id": "MSA-2026-0042",
        "effective_date": "2026-01-15",
        "parties": ["Acme Corp (Customer)", "Nordvik Cloud Ltd (Vendor)"],
        "scale": scale,
        "target_pages": target_pages,
        "articles": [],
    }

    total_chars = 0
    for article in articles:
        info = write_article(article, out_dir, filler_repeat)
        meta["articles"].append(info)
        total_chars += info["chars"]

    cover = textwrap.dedent(
        f"""
        # Master Services Agreement

        **Document ID:** {meta["document_id"]}
        **Effective Date:** {meta["effective_date"]}

        ## Parties

        - **Customer:** Acme Corp, a Delaware corporation
        - **Vendor:** Nordvik Cloud Ltd, a company incorporated in England and Wales

        ## Table of Contents

        """
    ).strip()

    toc_lines = [
        f"{a['id']}. [{a['title']}](article-{a['id']}-{slugify(a['title'])}/index.md)"
        for a in meta["articles"]
    ]
    cover += "\n" + "\n".join(toc_lines) + "\n\n"
    cover += (
        f"_Synthetic contract corpus for OpenViking L0/L1/L2 demo. "
        f"Estimated {meta['target_pages']} printed pages at scale={scale}._\n"
    )
    (out_dir / "00-cover-and-toc.md").write_text(cover, encoding="utf-8")
    total_chars += len(cover)

    meta["total_chars"] = total_chars
    meta["estimated_tokens_l2_full"] = total_chars // 4
    meta["estimated_pages"] = round(total_chars / 3000, 1)
    (out_dir / "manifest.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic MSA contract corpus")
    parser.add_argument(
        "--scale",
        choices=("quick", "demo", "full"),
        default="quick",
        help="quick ≈ 15 pages (fastest); demo ≈ 50 pages; full ≈ 1000 pages",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEMO_ROOT,
        help="Output directory for generated contract files",
    )
    args = parser.parse_args()

    if args.output.exists():
        import shutil

        shutil.rmtree(args.output)

    meta = build_contract(args.output, args.scale)
    print(f"Generated contract at {args.output}")
    print(f"  Articles: {len(meta['articles'])}")
    print(f"  Est. pages: {meta['estimated_pages']}")
    print(f"  Est. L2 tokens (full load): {meta['estimated_tokens_l2_full']:,}")


if __name__ == "__main__":
    main()
