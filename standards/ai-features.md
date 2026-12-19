# AI Features

Rules for shipping features that call an LLM: evals, guardrails, cost and failure handling.

## Before Building
- Write down what the feature must do and must never do, as eval cases, before writing prompts
- Prove the hardest part first with a small harness on recorded or realistic inputs
- Decide in writing what happens when the model is wrong, slow, refuses or is down

## Evals
- Every LLM feature has an eval set in the repository (`aikit eval`)
- Cases come from real or realistic inputs, including the rude, the tricky and the off-topic
- Include attack cases: prompt injection, fake "system" messages, pressure to break a rule
- Run each case several times (`--repeat 3`); a case that passes only sometimes is a failure
- Eval results gate the merge for prompt and model changes, like unit tests gate code
- Record pass rate, latency (p50 and p90) and cost per run; compare against the last run

## Guardrails
- Business rules live in code, not only in the prompt: tools validate their own inputs
  (a price tool rejects prices below the floor even if the model asks for one)
- Give the model the fewest tools it needs, each with a strict input schema
- Hand off to a person for complaints, refunds, legal or medical questions, and anything unclear
- Never put secrets, other customers' data or internal notes in a prompt
- Treat model output as untrusted input: validate it before it reaches a database, a payment or a page

## Reliability
- Timeouts on every model call; retries only where the SDK does not already retry
- A fallback for refusals and outages (another model, a fixed answer, or a hand-off)
- One conversation is processed by one worker at a time (a lock), so replies never cross
- Per-customer and per-account rate limits and spend caps

## Cost
- Log input and output tokens per request and per feature
- Route simple questions to a cheaper path (a fixed answer or a smaller model) only after
  an eval shows quality holds
- Cache stable prompt prefixes

## Before Launch
- [ ] Eval set passes at the agreed rate, with no flaky guardrail cases
- [ ] Attack cases pass
- [ ] Tool inputs validated server-side
- [ ] Fallback path tested by forcing a failure
- [ ] Spend cap and alerts configured
- [ ] Privacy notice covers what is sent to the model provider
