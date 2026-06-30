# Shared Project — Multi-Agent Handoff

This directory is the account-scoped shared filesystem for three Claude Code agents.

## Layout

| URI | Agent | Purpose |
|-----|-------|---------|
| `viking://resources/project/reviews/` | code-review | Review findings |
| `viking://resources/project/docs/` | documentation | Living documentation |
| `viking://resources/project/tests/` | test-generation | Test plans and generated tests |

## Flow

```
code-review  ──writes──▶  reviews/
                              │
documentation ◀──reads──┘    │
     │                         │
     └──writes──▶  docs/       │
                    │          │
test-generation ◀──reads── both ┘
     │
     └──writes──▶  tests/
```

Structured memory (`viking://user/default/memories/`) is shared across all agents via the OpenViking memory plugin — no custom integration required.
