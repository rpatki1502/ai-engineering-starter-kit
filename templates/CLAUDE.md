# Project instructions

Copy this file to the root of a repository as `CLAUDE.md` (or `AGENTS.md`) and fill in each section. Keep it short: an agent reads all of it on every session.

## What this is

One paragraph: what the product does, for whom, and what stage it is at.

## How to run it

```
install:    <command>
dev server: <command>   (http://localhost:<port>)
tests:      <command>
lint/types: <command>
evals:      aikit eval evals/<feature>/cases.jsonl --target evals/<feature>/target.py:stub
```

## Where things are

| Folder | What lives there |
|---|---|
| `src/...` | ... |

## Rules

- Follow the standards in `standards/` (or the `engineering-standards` MCP server). Read the ones that apply before changing code.
- Plan before code for anything bigger than a small fix (`skills/plan-before-code`).
- Business rules are enforced in code, not only in prompts.
- Never commit secrets. Run `aikit scan-diff` on the staged diff.
- Small pull requests, one concern each. Use `skills/ship-a-change`.
- Say what you checked and what you did not. Do not call work done without checking it.

## Decisions in force

The decision log is `DECISIONS.md`. The ones that most often matter:
- D1 ...

## Known gotchas

- ...
