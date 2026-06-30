# Personal AI Assistant Demo — Claude Code + OpenViking

A single Claude Code assistant with persistent memory across sessions. Personal context lives in `viking://user/memories/`; project files live in `viking://user/resources/`. Both are recalled automatically — no manual context stuffing.

## What is automatic

| Layer | Namespace | How |
|-------|-----------|-----|
| **Personal memory** | `viking://user/memories/` | Plugin hooks: auto-recall on prompt, auto-capture on stop |
| **Project resources** | `viking://user/resources/` | Auto-recall on prompt (when `OPENVIKING_RECALL_USER_RESOURCES=1`); agent publishes via MCP `write` |
| **Semantic index** | both | OpenViking server after capture and `write(wait=true)` |

As a user you only: start the server → run one-time setup → launch the assistant → talk naturally across sessions.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    OpenViking Server                         │
│  viking://user/memories/   ← plugin auto recall + capture    │
│  viking://user/resources/  ← plugin auto recall + MCP write  │
└────────────────────────────┬────────────────────────────────┘
                             │ hooks (automatic) + MCP (on demand)
                    ┌────────▼────────┐
                    │ Personal        │
                    │ AI Assistant    │
                    │ (Claude Code)   │
                    └─────────────────┘
```

## Prerequisites

- OpenViking server running locally:

```bash
openviking-server --config ~/.openviking/ov.conf
# or: openviking-server --config "/Users/kromashk/Desktop/OV Test/ov.conf"
```

- Claude Code 2.0+ with the [OpenViking memory plugin](../OpenViking/examples/claude-code-memory-plugin)

Verify server health:

```bash
curl http://127.0.0.1:1933/health
```

## One-time setup

```bash
bash multi-sessions/scripts/enable-plugin.sh
bash multi-sessions/scripts/setup-viking-fs.sh
source ~/.zshrc
```

Verify:

```bash
type claude    # should print: claude is a shell function
ov tree viking://user/memories -L 2
ov tree viking://user/resources -L 2
```

## Launch the assistant

```bash
./multi-sessions/scripts/launch-assistant.sh
```

This starts Claude Code in `multi-sessions/` with:

- OpenViking memory plugin enabled
- `OPENVIKING_RECALL_USER_RESOURCES=1` — auto-recall includes project resources
- Higher recall budget for personal + project context

Inside Claude Code, confirm the plugin is active:

- `/plugins` → **openviking-memory** installed, **openviking** MCP connected
- `/mcp` → OpenViking server URL shown
- `/openviking-memory:ov` → server health and recall stats

## Demo flow (manual)

Run the assistant yourself across **multiple separate sessions** (quit and relaunch between them). No pre-populated memories — everything accumulates from your conversation.

**Session 1 — personal context**

Tell the assistant about yourself: name, timezone, communication preferences, working style, recurring meetings, or standing priorities. These are captured automatically into `viking://user/memories/`.

**Session 2 — project work**

Share a project: paste a code snippet, describe architecture, or ask it to save a design doc. The assistant should publish artifacts to `viking://user/resources/projects/<name>/`. Ask it to help with a task using what it knows about your preferences.

**Session 3 — continuity check**

Start fresh. Ask something that requires both personal context (from session 1) and project knowledge (from session 2). The assistant should answer without you re-stating anything.

Inspect what was stored:

```bash
ov tree viking://user/memories -L 3
ov tree viking://user/resources -L 3
ov find "your query" --uri viking://user/memories
ov find "your query" --uri viking://user/resources
```

## MCP tools used

| Tool | Role |
|------|------|
| `write` | Publish project files to `viking://user/resources/` |
| `read` / `list` / `glob` | Browse and read stored resources |
| `search` / `find` | Semantic lookup beyond auto-recall |
| `remember` | Explicit immediate memory when the user asks |

## Configuration

The launch script sets these environment variables:

| Variable | Value | Effect |
|----------|-------|--------|
| `OPENVIKING_MEMORY_ENABLED` | `1` | Enable memory plugin |
| `OPENVIKING_RECALL_USER_RESOURCES` | `1` | Include `viking://user/resources/` in auto-recall |
| `OPENVIKING_RECALL_LIMIT` | `8` | More items per turn |
| `OPENVIKING_RECALL_TOKEN_BUDGET` | `3000` | Larger inline recall budget |

Debug logging: `OPENVIKING_DEBUG=1` → `~/.openviking/logs/cc-hooks.log`

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| Plugin not recalling | `bash multi-sessions/scripts/enable-plugin.sh`, restart Claude |
| Resources not in recall | Confirm launch via `launch-assistant.sh` (sets `OPENVIKING_RECALL_USER_RESOURCES=1`) |
| `SessionStart` hook error | Path with spaces — run `bash multi-agents/scripts/fix-plugin-hooks.sh` |
| Agent used `add_resource`, got a directory tree | `forget` the bad URI, re-run with MCP `write` |
| No `write` MCP tool | Reinstall OpenViking from this repo and restart server |
