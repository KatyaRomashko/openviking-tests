# Agent task prompts

All deliverables go to OpenViking via MCP **`write`** (not `add_resource`).

## Code Review

```
Analyze viking://resources/project/app.py. Find bugs, style issues, security vulnerabilities, and architectural problems. Publish a structured Markdown report with MCP write to viking://resources/project/reviews/review_20260329.md (mode=replace, wait=true). Assign priority to each issue: critical, high, medium, low.
```

## Documentation

```
Read all files under viking://resources/project/reviews/. Update viking://resources/project/docs/README.md with MCP write. Explain why the code is written as it is and how to avoid identified problems. Focus on critical findings. Include update date and review links.
```

## Test Generation

```
Read viking://resources/project/app.py and all reports in viking://resources/project/reviews/. Generate unit tests covering critical and high-priority findings. Publish with MCP write to viking://resources/project/tests/test_app.py. Comment which finding each test covers.
```
