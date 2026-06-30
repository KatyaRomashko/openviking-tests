# TaskFlow Lite

Minimal task management module used in the multi-agent OpenViking demo.

## Overview

`app.py` provides in-memory user registration, authentication, task CRUD, and a simple export report.

## Modules

| Module | Description |
|--------|-------------|
| `app.py` | Core task and user management |

## Usage

```bash
python app.py
```

## Known limitations

- State is persisted to a local pickle file under `/tmp/`.
- Database search helpers assume PostgreSQL is available locally.

## Documentation history

| Date | Change | Source review |
|------|--------|---------------|
| 2026-03-29 | Initial stub documentation | — |

> This file will be updated by the **documentation agent** after code review findings are published under `reviews/`.
