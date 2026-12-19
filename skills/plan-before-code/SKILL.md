---
name: plan-before-code
description: Use before starting any feature, migration or redesign bigger than a small fix — restate the goal, list what is unknown, write the decisions that need an owner, and get a short plan approved before writing code. Also use when a request is ambiguous or when work starts drifting from what was asked.
---

# Plan before code

An agent can write a lot of code quickly. Wrong code written quickly is the most expensive kind. Spend the first minutes making sure the work is the right work.

## 1. Restate the goal

Write one sentence: who it is for, what changes for them, and how we will know it works. If you cannot write that sentence, ask; do not guess.

## 2. Read before deciding

Read the project's instructions (`CLAUDE.md`), the decision log (`DECISIONS.md`), and the code you are about to change. Say which parts you read and which you are assuming. Never present a guess as a finding.

## 3. List the unknowns and the risky part

- What could make this impossible or expensive? Test that first, with the smallest experiment (a script, a harness, a spike), before building the rest.
- What needs a decision from the owner (cost, scope, a third-party service, anything hard to undo)?

## 4. Log decisions

Add each decision to `DECISIONS.md` (see `templates/DECISIONS.md`): an id, what was decided, the options considered, who decided, the date, and what would make us revisit it. Decisions that are the owner's to make get a recommendation, not a choice made silently.

## 5. Write a short plan

Use `templates/PLAN.md`. Each step:
- changes one thing,
- can be checked on its own (a test, a screenshot, a measured number),
- names the files it touches.

Big rollouts go in batches, each mergeable alone. Stop and get the plan approved.

## 6. Keep to it

If the work grows beyond the plan, say so before doing more. If new information contradicts an earlier decision, raise the conflict instead of quietly working around it.
