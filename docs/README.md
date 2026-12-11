# Docs — router

This directory holds what is true about the design, not the design's data. It routes by the
question a reader has; it is not an index of every page.

| I want to… | Read |
|---|---|
| understand why this design is what it is | [explanation/philosophy.md](explanation/philosophy.md) |
| understand why the tools are shaped this way | [explanation/tool-design.md](explanation/tool-design.md) |
| see what is still open | [roadmap.md](roadmap.md) |
| understand why a past choice changed | [decisions/](decisions/) |
| look up the current system | [reference/architecture.md](reference/architecture.md) |
| look up the facts a specialization fills | [reference/host-facts.md](reference/host-facts.md) |
| create a specialized instance | [how-to/specialize.md](how-to/specialize.md) |
| evaluate whether a skill is selected and followed | [how-to/evaluate-a-skill.md](how-to/evaluate-a-skill.md) |
| add or change a state record type | [reference/state-protocol.md](reference/state-protocol.md) |
| write or review a state transition matrix | [../.agents/skills/state-transition-matrix/SKILL.md](../.agents/skills/state-transition-matrix/SKILL.md) |
| author or inspect a skill package | [reference/skills.md](reference/skills.md) |
| do a recurring procedure | [how-to/specialize.md](how-to/specialize.md) or a skill in `.agents/skills/` |

## Type directories

- `explanation/` — why the current design is reasonable. Narrative, not procedure. `philosophy.md`
  is a page here, not a type directory.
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
- An explanation must remain true when every tool and area is renamed. A sentence that names a
  tool, area, command or file belongs in reference or the owner page.
- Pages link to generated truth (`workspace spec`, `workspace check`) instead of copying
  exhaustive lists.
- Write an ADR when a choice changes a dependency direction, ownership, a long-lived format or
  interface, optionality, or a rule a future session must follow. A page move, wording change or
  tool implementation detail does not earn one.
- Every page is English.
