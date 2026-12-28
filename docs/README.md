# Docs — router

This directory holds what is true about the design, not the design's data. It routes by the
question a reader has; it is not an index of every page.

An AI assistant starting a session follows `AGENTS.md` first; this page answers where a topic
lives, and every owner document or reference owns its exact rule.

| I want to… | Read |
|---|---|
| understand why this design is what it is | [explanation/philosophy.md](explanation/philosophy.md) |
| understand why the tools are shaped this way | [explanation/tool-design.md](explanation/tool-design.md) |
| learn the workspace vocabulary in one page | [reference/concepts.md](reference/concepts.md) |
| see what is still open | [roadmap.md](roadmap.md) |
| understand why a past choice changed | [decisions/](decisions/) |
| look up the current system | [reference/architecture.md](reference/architecture.md) |
| look up the Start/Finish lifecycle, admission rules, phase tables or root views | [reference/lifecycle.md](reference/lifecycle.md), [../tools/README.md](../tools/README.md), [reference/architecture.md](reference/architecture.md), [ADR 0050](decisions/0050-two-phase-lifecycle.md) |
| look up the tools, areas and owner documents | [reference/roles.md](reference/roles.md) |
| look up the tool output contract: streams, exit codes, event grammar, structured formats and version display | [reference/output-contract.md](reference/output-contract.md) |
| look up which generated views are tables, their exact columns, cell and empty rules, or the narrative/ledger/checklist exceptions | [reference/view-format.md](reference/view-format.md), [ADR 0051](decisions/0051-generated-record-views-are-tables.md), [reference/state-protocol.md](reference/state-protocol.md) |
| look up the timestamp format | [reference/time.md](reference/time.md) |
| look up the ID format and ordering | [reference/ids.md](reference/ids.md) |
| look up the facts a specialization fills | [reference/host-facts.md](reference/host-facts.md) |
| look up optional-tool policy and the Enablement contract | [reference/optional-tools.md](reference/optional-tools.md) |
| start a new workspace with an AI assistant | [how-to/start.md](how-to/start.md) |
| create a specialized instance | [how-to/specialize.md](how-to/specialize.md) |
| send a local change back to the template | [how-to/sync-with-template.md](how-to/sync-with-template.md) |
| check for or apply a template update | [how-to/apply-template-update.md](how-to/apply-template-update.md) |
| look up the update tool, cache layout, retry/deadline or release contract | [../tools/update/README.md](../tools/update/README.md), [ADR 0048](decisions/0048-bound-update-retries-with-an-invocation-deadline.md) |
| evaluate whether a skill is selected and followed | [how-to/evaluate-a-skill.md](how-to/evaluate-a-skill.md) |
| look up a skill's evaluation cases | [reference/skill-evals/](reference/skill-evals/) |
| look up a local fact or policy | [../tools/handbook/README.md](../tools/handbook/README.md) |
| run the startup and finish checklists and read the required local routes before acting | [../AGENTS.md](../AGENTS.md), [reference/lifecycle.md](reference/lifecycle.md), [../tools/handbook/README.md](../tools/handbook/README.md) |
| add or change a protocol or its STM | [reference/protocol.md](reference/protocol.md) |
| add or change a state record type | [reference/state-protocol.md](reference/state-protocol.md) |
| author or change memory kinds, sources and entries | [reference/memory-protocol.md](reference/memory-protocol.md) |
| write or review a state transition matrix | [../.agents/skills/state-transition-matrix/SKILL.md](../.agents/skills/state-transition-matrix/SKILL.md) |
| author or inspect a skill package | [reference/skills.md](reference/skills.md) |
| do a recurring procedure | [how-to/specialize.md](how-to/specialize.md) or a skill in `.agents/skills/` |

## Foundational decisions

The decisions directory is chronological, not a reading path. If you are new and need the main
shape without reading all of it, start with:

- [0001 — Docs are routers](decisions/0001-docs-are-routers.md)
- [0003 — Adapter architecture](decisions/0003-adapter-architecture.md)
- [0020 — How-to headings are verb-led](decisions/0020-how-to-headings-are-verb-led.md)
- [0031 — Tool order derives from base order and names](decisions/0031-tool-order-derives-from-base-order-and-names.md)
- [0032 — Onboarding is generic and optional is owner choice](decisions/0032-onboarding-is-generic-and-optional-is-owner-choice.md)
- [0040 — State protocols own their semantics](decisions/0040-state-protocols-own-their-semantics.md)
- [0041 — Template releases use annotated SemVer tags and Agent-merged snapshots](decisions/0041-template-releases-use-annotated-semver-tags-and-agent-merged-snapshots.md)
- [0043 — Handbook is required and its routes are read before work](decisions/0043-handbook-is-required-and-its-routes-are-read-before-work.md)
- [0044 — Harness runtime temp stays outside the workspace](decisions/0044-harness-runtime-temp-stays-outside-the-workspace.md)
- [0047 — Adopt a tool output contract](decisions/0047-adopt-a-tool-output-contract.md)
- [0048 — Bound update retries with an invocation deadline](decisions/0048-bound-update-retries-with-an-invocation-deadline.md)
- [0049 — Explicit startup order drives the generated startup view](decisions/0049-explicit-startup-order.md)
- [0050 — Start and Finish are a symmetric two-phase lifecycle](decisions/0050-two-phase-lifecycle.md)
- [0051 — Generated record views are tables](decisions/0051-generated-record-views-are-tables.md)

## Type directories

- `explanation/` — why the current design is reasonable. Narrative, not procedure. `philosophy.md`
  is a page here, not a type directory.
- `reference/` — stable facts and contracts: the system now, the facts a specialization fills.
- `how-to/` — procedures: prerequisites, steps, verification. One page answers one goal; step
  headings are verb-led and unnumbered, and a numbered list carries a sequence inside a step.
  [ADR 0020](decisions/0020-how-to-headings-are-verb-led.md) owns this rule.
- `decisions/` — architecture decision records: one decision per file, four-digit numbering.

## Subject layers

A type directory may contain at most one subject layer:

```text
docs/<type>/<subject>/<page>.md
```

A subject directory is allowed only when:

- it holds at least two Markdown pages;
- every page belongs to that type;
- the pages share one stable subject, not a status, tool, version or temporary arrangement;
- its name is lowercase and hyphenated and names the subject, not the type;
- it has no `README.md` or index page;
- it has no further directories;
- it is reachable from this router or an existing owner page.

A single page stays at the type root. If a subject falls back to one page, the page moves to the type
root and the subject directory disappears. `decisions/` stays flat because an ADR's identity is its
number. [ADR 0018](decisions/0018-subject-layers-under-docs-types.md) owns this rule.

## Rules

- One page answers one question; its type is the first directory under `docs/`.
- `docs/` root holds only `README.md` and `roadmap.md`; every other page lives in a type
  directory.
- Adding a page means adding a file in the right directory, or in an allowed subject layer. Adding a
  new type directory is additive; existing pages never move.
- No hand-maintained corpus index. A list over documents is generated or absent; this router
  routes by question instead.
- The root [README](../README.md) links this router, and every page under `how-to/` is named
  here; both rules are checked by `check`.
- An explanation must remain true when every tool and area is renamed. A sentence that names a
  tool, area, command or file belongs in reference or the owner page.
- Pages link to generated truth (`python tools/tools.py spec`, `python tools/tools.py startup`,
  `python tools/tools.py finish`, `python tools/tools.py check`) instead of copying exhaustive
  command lists.
- Write an ADR when a choice changes a dependency direction, ownership, a long-lived format or
  interface, optionality, or a rule a future session must follow. A page move, wording change or
  tool implementation detail does not earn one.
- Every page is English.
