# Multi-Agent Demo — Claude Code + OpenViking

Connect three agents to one OpenViking server. **No bash sync, no custom code** — agents publish via OpenViking MCP; memory flows via the memory plugin automatically.

## What is automatic

| Layer | How | Who configures |
|-------|-----|----------------|
| **Structured memory** (facts, conventions) | Plugin hooks: recall on prompt, capture on stop | `enable-plugin.sh` once |
| **Project files** (reviews, docs, tests) | Agents call MCP **`write`** | `CLAUDE.md` per agent |
| **Semantic index** | Server after each `write(wait=true)` | OpenViking server |

As a user you only: start the server → run `enable-plugin.sh` once → launch agents.

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    OpenViking Server                         │
│  viking://resources/project/     ← MCP write (agents)        │
│  viking://user/.../memories/     ← plugin auto recall/capture│
└────────────┬─────────────────────┬───────────────────────────┘
             │ MCP                 │ hooks (automatic)
     ┌───────┴───────┐     ┌───────┴───────┐     ┌────────────┐
     │  code-review  │     │ documentation │     │  test-gen  │
     └───────────────┘     └───────────────┘     └────────────┘
```

| Agent | Publishes via MCP `write` to |
|-------|------------------------------|
| code-review | `viking://resources/project/reviews/*.md` |
| documentation | `viking://resources/project/docs/README.md` |
| test-generation | `viking://resources/project/tests/test_app.py` |

**Never use `add_resource` for agent deliverables** — it parses Markdown into directory trees.

## Prerequisites

- OpenViking server with MCP **`write`** tool (this repo includes it; reinstall if you use pipx):

```bash
pipx install --force "/Users/kromashk/Desktop/OV Test/OpenViking"
openviking-server --config ~/.openviking/ov.conf
```

- Claude Code 2.0+ with the [memory plugin](../OpenViking/examples/claude-code-memory-plugin)

## One-time setup

```bash
bash multi-agents/scripts/enable-plugin.sh
bash multi-agents/scripts/fix-plugin-hooks.sh   # if path contains spaces (OV Test)
bash multi-agents/scripts/setup-viking-fs.sh
bash multi-agents/scripts/seed-project.sh       # seeds app.py into Viking once
source ~/.zshrc
```

Verify:

```bash
curl http://127.0.0.1:1933/health
type claude    # shell function
ov tree viking://resources/project -L 2
```

## Run agents

```bash
./multi-agents/scripts/launch-agent.sh code-review
./multi-agents/scripts/launch-agent.sh documentation
./multi-agents/scripts/launch-agent.sh test-generation
```

Prompts: `multi-agents/project/PROMPTS.md`

## Example workflow

1. **code-review** — `read` app.py → `write` review to `viking://resources/project/reviews/review_20260329.md`
2. **documentation** — `read` reviews → `write` `viking://resources/project/docs/README.md`
3. **test-generation** — `read` reviews + docs → `write` `viking://resources/project/tests/test_app.py`

Memory from all sessions is auto-recalled in the next agent — no manual sync.

## MCP tools used

| Tool | Role |
|------|------|
| `write` | Publish flat files (reviews, docs, tests) |
| `read` / `list` / `glob` | Read project artifacts |
| `search` / `find` | Semantic lookup |
| `remember` | Explicit memory when needed |
| `forget` | Remove a wrongly created directory before re-writing |

## Local `multi-agents/project/`

Reference copy for seeding and human inspection. **Agents hand off through OpenViking only** — not through local disk.

`seed-project.sh` / `sync-project-to-viking.sh` are for initial seeding or recovery, not part of the normal agent loop.

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| Agent used `add_resource`, got a directory tree | `forget` the bad URI, re-run with MCP `write` |
| No `write` MCP tool | Reinstall OpenViking from this repo (`pipx install --force ...`) and restart server |
| Plugin not recalling | `bash multi-agents/scripts/fix-plugin-hooks.sh`, restart Claude |
| `SessionStart` hook error | Path with spaces — run `fix-plugin-hooks.sh` |
