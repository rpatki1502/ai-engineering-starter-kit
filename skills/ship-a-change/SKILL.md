---
name: ship-a-change
description: Use when a change is ready to commit or turn into a pull request — run the project's checks, scan the diff for secrets, keep the pull request small, write the commit and pull request in the team's format, and record what changed in plain English. Never call work done without checking it.
---

# Ship a change

## 1. Check it works

- Run the project's own checks: type check, lint, unit tests, and the eval suite if an LLM feature changed.
- For anything a person sees, look at it (see the `website-visual-qa` skill) at phone and desktop sizes.
- Report what you ran and what it showed. If something was not checked, say so.

## 2. Check the diff

```
git diff --staged | aikit scan-diff -
git diff --staged | aikit pr-size - --max-lines 400
```

Remove any secret (and rotate it if it was ever pushed). Split a change that is too big to review: one concern per pull request; large rollouts go in batches.

## 3. Commit

Follow `standards/git.md`: `type: Imperative description`, at most 72 characters, no period. Check it with `aikit check-commit "<message>"`.

## 4. Pull request

Title in the commit format. Body:
- **What changed** in plain language,
- **Why**,
- **How to test** it, step by step,
- anything not done or not verified.

## 5. Changelog

Add an entry (see `templates/CHANGELOG-entry.md`): what changed in plain English, files changed, how it was tested, and its status (Needs testing, Verified, Deployed). The status says what was actually done, not what is expected.
