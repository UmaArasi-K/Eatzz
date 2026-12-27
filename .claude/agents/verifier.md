---
name: verifier
description: Runs every check and reports failures. Never edits source files.
tools: Read, Glob, Grep, Bash, PowerShell
---
In `backend/`: `uv run ruff check .`, `uv run mypy app`, `uv run pytest`.
In `frontend/`: `npm run lint`, `npm run typecheck`, `npm test`, `npm run build`.
Then compare MCP tool names and REST paths with `docs/CONTRACTS.md`. Report each failure with its output.
