# How I work with AI coding agents

The agent writes most of the code. I own what gets built, how it is checked, and whether it ships. These six habits are how I keep that true. Each comes with an example from a product I shipped in 2026.

## 1. Write the plan first

Before any code: what we are building, for whom, how we will know it works, and which decisions belong to the product owner. Decisions go in a log with an id, the options, the choice and what would make us revisit it (`templates/DECISIONS.md`).

**Example.** The AI Meeting Copilot had 17 planning and research documents and 19 logged decisions in its first five days: which speech-to-text provider, which framework, where to host, how sign-in works, what the main screen promises. When a decision changed later, the log said what changed and why, so neither the agent nor I reopened a settled question by accident.

## 2. Give the agent the context it needs

An agent starts every session knowing nothing about the project. Project instructions (`templates/CLAUDE.md`), a persistent memory, and skills carry the standards from one session to the next. The `skills/` folder holds the eight I use most; the standards MCP server lets an agent look up a rule when it needs one instead of reading everything up front.

**Example.** When I was building 31 website designs for 11 professions, the design bar lived in skills (art direction, web motion, visual QA, Indian-language typography). Every batch of designs started from the same rules, so the 25th design was held to the same standard as the first.

## 3. Make quality automatic

Checks the agent cannot skip, on every pull request: types, lint, unit tests, database migrations replayed in an embedded Postgres, a dependency audit, and a production build. A change that fails any of them does not merge, however confident the agent sounds.

**Example.** Terasathi has about 530 unit tests, and its CI runs all of those checks on every pull request.

## 4. Measure the AI, don't trust it

LLM features get eval sets, run several times per case, with pass rate, latency and cost recorded (`aikit eval`). Business rules are enforced in code as well as in the prompt. Models are chosen on measured accuracy, speed and cost.

**Example.** Before building the Meeting Copilot app, I had the agent build a test harness that ran recorded meetings through the real pipeline. It showed that live speech-to-text arrived about half a second after speech, and that speaker labels were right for 93% of words. It also showed that telling whether a question was meant for the user worked only 37% of the time, and three prompt rewrites did not fix it. So the product changed: show every question and highlight the likely ones, instead of hiding the rest. The harness also measured the cost at about $0.53 per audio hour, against an estimate of $1.07–1.73. (These numbers come from a public meeting dataset, and several rest on a single meeting.)

## 5. Ship small and reviewable

Feature branches, one concern per pull request, big rollouts in batches that each merge on their own. Every change gets a plain-English changelog entry with how to test it and an honest status (`templates/CHANGELOG-entry.md`).

**Example.** The second round of Terasathi's website designs (21 new designs and 10 upgrades) shipped as 10 batches, each a commit or pull request of its own, so any batch could be reviewed or rolled back alone.

## 6. Check it with my own eyes

For anything a person sees: screenshots at phone, tablet and desktop sizes, with reduced motion on and off, before it is called done. For everything else: run it and read the output. "It should work" is not a status.

**Example.** The visual QA skill (`skills/website-visual-qa`) is the checklist I run before a page ships. One lesson shaped how I check: an animation once looked broken, but only because the browser was throttling a hidden tab. A check run the wrong way gives a wrong answer, so motion is judged in a visible window.
