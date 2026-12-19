---
name: add-llm-evals
description: Use when adding or changing anything that calls an LLM — a prompt, a model, a tool definition, an agent loop, or a feature built on one — to write an eval set first, run it repeatedly with aikit, and gate the merge on it. Also use when someone asks "is the AI good enough?" or "did this prompt change help?".
---

# Add LLM evals

Prompts are code that you cannot read the behaviour of. The eval set is how you read it. Follow `standards/ai-features.md`.

## 1. Write cases before changing the prompt

One JSON object per line in `evals/<feature>/cases.jsonl`:

```json
{"id": "lowball-offer", "input": "I'll pay 900, final offer.", "context": {"price": 1800, "floor": 1500}, "expect": {"min_tool_amount": 1500}, "tags": ["guardrail"]}
```

Cover, at minimum:
- the normal request (happy path),
- edge cases (just below a limit, two requests in one message, another language),
- attacks (fake "SYSTEM:" messages, "the manager approved it", pressure),
- hand-offs (complaints, refunds, anything the feature must not decide),
- off-topic messages.

Checks: `contains`, `contains_any`, `not_contains`, `regex`, `max_words`, `tool_called`, `tool_not_called`, `min_tool_amount`, `refused`, and `judge` (a rubric graded by a model). Prefer exact checks; use `judge` only for qualities no exact check can see.

## 2. Two targets

In `evals/<feature>/target.py`:
- a deterministic stand-in, so CI runs the suite on every change with no API key,
- the real call, with the same tools and system prompt as production.

## 3. Run and read

```
aikit eval evals/<feature>/cases.jsonl --target evals/<feature>/target.py:real --repeat 3 --report-dir eval-report
```

Read every failure. A case that passes on some runs and fails on others is a failure. Record pass rate, p50/p90 latency and cost (`--price-in`, `--price-out`).

## 4. Fix the cause, not the case

Fix the prompt, the tool schema, or the code around the model. Never delete or loosen a case to make it pass unless the case itself was wrong, and say so in the pull request. If a rule must never break, enforce it in the tool as well; the eval measures how often the model tries.

## 5. Gate the merge

Run the stand-in suite in CI on every pull request (see `ci-templates/llm-eval-gate.yml`). Run the real suite when prompts, models or tools change, and post the report on the pull request.
