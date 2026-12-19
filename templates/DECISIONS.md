# Decision log

One row per decision that someone could later ask "why did we do it this way?" about: architecture, data, security, third-party services, cost, scope, and anything deliberately not done. Agents read this before proposing changes, so a settled question is not reopened by accident.

| ID | Decision | Options considered | Chosen, and why | Owner | Date | Revisit if |
|---|---|---|---|---|---|---|
| D1 | Web app framework | Next.js; Vite + React | Vite + React: no server rendering needed, simpler deploy | Product owner | 2026-01-15 | We need SEO pages |
| D2 | What the screen promises when a measured result is weak | Hide uncertain items; show all and highlight likely ones | Show all, highlight likely: the measured hit rate was too low to hide anything | Product owner | 2026-01-16 | Hit rate passes 80% on real data |

## Waiting for a decision

| ID | Question | Recommendation | Blocks |
|---|---|---|---|
| D3 | ... | ... | ... |

The rows above are examples. Replace them.
