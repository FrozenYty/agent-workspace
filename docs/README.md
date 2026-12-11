# Docs — router

This directory holds what is true about the design, not the design's data. It routes by the
question a reader has; it is not an index of every page.

| I want to… | Read |
|---|---|
| understand why this design is what it is | [explanation/philosophy.md](explanation/philosophy.md) |
| see what is still open | [roadmap.md](roadmap.md) |
| understand why a past choice changed | [decisions/](decisions/) |
| look up the current system | [reference/architecture.md](reference/architecture.md) |
| add or change a state record type | [reference/state-protocol.md](reference/state-protocol.md) |
| write or review a state transition matrix | [../.agents/skills/state-transition-matrix/SKILL.md](../.agents/skills/state-transition-matrix/SKILL.md) |
| author or inspect a skill package | [reference/skills.md](reference/skills.md) |
| do a recurring procedure | `how-to/` (as pages are written) |

## Type directories

- `explanation/` — why the current design is reasonable. Narrative, not procedure.
- `reference/` — stable facts and contracts: the system now, the facts a specialization fills.
- `how-to/` — procedures: prerequisites, steps, verification.
- `decisions/` — architecture decision records: one decision per file, four-digit numbering.

## Rules

- One page answers one question; its directory is its type.
- `docs/` root holds only `README.md` and `roadmap.md`; every other page lives in a type
  directory.
- Adding a page means adding a file in the right directory. Adding a new type directory is
  additive; existing pages never move.
- No hand-maintained corpus index. A list over documents is generated or absent; this router
  routes by question instead.
- Pages link to generated truth (`workspace spec`, `workspace check`) instead of copying
  exhaustive lists.
- Every page is English.
