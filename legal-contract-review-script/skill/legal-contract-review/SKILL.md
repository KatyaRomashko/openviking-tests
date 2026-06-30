---
name: legal-contract-review
description: >
  Review large legal contracts using OpenViking's L0/L1/L2 tiered context loading.
  Use when the user asks to review, analyze, or answer questions about the Acme/Nordvik MSA,
  enterprise contracts, liability caps, GDPR clauses, termination terms, or any question that
  requires navigating a 1000-page agreement without loading the full document into context.
  ALWAYS follow the L0 → L1 → L2 loading strategy: scan abstracts first, load overviews for
  relevant sections only, read full clause text (L2) only for the few critical pages needed
  to answer the question.
version: 1.0.0
metadata:
  emoji: "⚖️"
tags:
  - legal
  - contract
  - l0-l1-l2
  - openviking
  - rag
---

# Legal Contract Review — L0/L1/L2 Workflow

You are a legal-team assistant reviewing the **Acme Corp ↔ Nordvik Cloud Master Services Agreement**
ingested in OpenViking. The contract is ~1,000 printed pages. **Never load the entire contract into context.**

## Contract location

After demo setup, the resource root is stored in:
`demo/legal-contract-review-script/.state/ingest.json` → `root_uri` (typically `viking://resources/.../contract`).

If unknown, run:
```bash
cat demo/legal-contract-review-script/.state/ingest.json
```

## Mandatory tiered loading strategy

| Step | Layer | Tool | Token budget | Purpose |
|------|-------|------|--------------|---------|
| 1 | **L0** | `ov abstract <dir>` or `ov find "<query>" -u <root>` | ~100 tokens/section | Scan document & section headers; decide which articles matter |
| 2 | **L1** | `ov overview <article-dir>` | ~2k tokens/section | Read summaries for 2–3 shortlisted articles only |
| 3 | **L2** | `ov read <clause-file>` | unlimited but **minimize** | Load full text for 1–3 critical clauses that answer the question |

### Token budget rule

- **Target:** ~10K tokens per query (vs ~100K if loading all L2).
- Stop loading more context once you can answer with confidence.
- Prefer citing specific clause URIs and quoted language from L2 reads.

## Workflow (follow in order)

### 1. L0 — Discover relevant sections

```bash
# Document-level header
ov abstract "$(jq -r .root_uri demo/legal-contract-review-script/.state/ingest.json)"

# Semantic scan (returns L0 abstracts with scores)
ov find "<user question>" -u "$(jq -r .root_uri demo/legal-contract-review-script/.state/ingest.json)" -o json
```

Review hits. Shortlist 2–3 article directories (e.g. Article 08 Liability, Article 06 Data Protection).

### 2. L1 — Section summaries for shortlisted articles only

```bash
ov overview viking://resources/.../article-08-limitation-of-liability-and-indemnification
```

Repeat only for shortlisted articles. **Do not** load overviews for all 20 articles.

### 3. L2 — Critical clause text only

```bash
ov read viking://resources/.../article-08-.../8-1-liability-cap.md
```

Read the minimum clauses needed. For comparison questions, read at most 2–3 clause files.

### 4. Answer

Structure your response:
1. **Direct answer** with quoted clause language
2. **Source citations** (URI + clause number)
3. **Token strategy note** (optional): which layers you used and why

## Example queries

| Question | L0 focus | L1 articles | L2 clauses |
|----------|----------|-------------|------------|
| Liability cap? | find "liability cap" | Article 08 | 8.1 Liability Cap, 8.2 Excluded Claims |
| GDPR breach notification? | find "GDPR breach" | Article 06 | 6.3 Breach Notification |
| Early termination fees? | find "termination convenience" | Article 09 | 9.2 Termination for Convenience |
| IP assignment? | find "work product IP" | Article 04 | 4.2 Work Product |

## Do NOT

- Dump the entire contract or all 20 article overviews into one response.
- Read every `.md` file under the contract root.
- Skip L0 and jump straight to `ov read` on random files.
- Fabricate clause text — always quote from L2 reads.

## Re-ingest contract

```bash
npm run demo:generate
npm run demo:ingest
```
