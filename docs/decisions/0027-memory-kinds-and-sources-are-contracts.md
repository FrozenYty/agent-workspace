# 0027 — Memory kinds and sources register through contracts

- **Status:** Superseded
- **Date:** 2026-12-15
- **Supersedes:** 0009, 0025
- **Superseded by:** 0028

## Context

Memory entries were four one-line list labels plus a single `Evidence:` line, with one fixed body
shape and a single-line evidence field. That shape could not carry a mechanism, examples,
alternatives, a detailed event or re-runnable proof, and a generic `Evidence`/`Former claim`/
`Related` section would overlap the kind's own structure. The owner decided: keep the eight
frontmatter fields unchanged; let kinds own their sections; let evidence be a role over those
sections; keep `Prevents` and `Former claim` as record lines; use inline links for relations; only
kinds and sources that satisfy their contracts register. Memory becomes a single protocol surface
(ADR 0026) whose body is owned by the primary kind.

## Decision

- Memory has one protocol, `memory-entry`, in `tools/memory/protocol.toml` with companion
  `tools/memory/stm.md`. Its frontmatter remains exactly the eight existing fields; its lifecycle,
  commands and views are the protocol's.
- The body is `# <claim> — YYYY-MM-DD`, a required `**Prevents:**` record line, the primary kind's
  H2 sections in order, and an optional `**Former claim:**` record line. There are no optional
  content sections and no core H2 sections. H3 headings, lists, tables and code are allowed inside
  a section.
- **Evidence is a role, not a section.** Each kind declares `evidence_sections`; the source's
  `evidence_checks` run only on those sections. `memory verify` and `memory check` use the same
  sections; proof elsewhere does not satisfy a source check.
- **Relations are inline links**, not a section or field. `memory check` validates their targets.
  Reserved section names are `Prevents`, `Former claim`, `Evidence` and `Related`.
- Four kinds are registered: warning, concept, precedent and preference. Their sections and
  evidence sections are:
  - warning: When it applies / Symptoms / Mechanism / What to do; evidence Symptoms, Mechanism,
    What to do.
  - concept: Mechanism / Examples / Failure modes / Limits; evidence Examples, Failure modes.
  - precedent: Context / Options / Decision / Consequences / Revisit when; evidence Context,
    Consequences; at least two options.
  - preference: Rule / Scope / Why / Exceptions; evidence Why; exceptions are explicit.
- `kinds` is ordered: the primary kind owns the sections and the validator; later kinds are tags.
  A detailed event is not a fifth kind: its reusable conclusion picks one of the four, and the event
  narrative and logs live in that kind's sections and evidence sections. If an event yields several
  claims, split them and link the primary one.
- **Kind contract:** `schema = 2`, `surface = "memory"`, `surface_api = 1`, `kind_contract = 1`,
  identity/tag/order/summary/description/use_when, `entry = "adapter.py"`, non-empty unique
  `sections`, non-empty `evidence_sections` subset, no reserved names, an `adapter.py` exposing
  `validate(entry, engine)`, and a `README.md`. The manifest, sections, evidence role and adapter
  are a load-time failure when non-compliant; only compliant kinds register.
- **Source contract:** `schema = 2`, `surface = "memory"`, `surface_api = 1`, `source_contract = 1`,
  unique order, when/summary/description, compilable `evidence_checks`, optional `adapter.py`
  validate. Only compliant sources register; checks do not execute commands or fetch URLs; `native`
  is not a source.
- The existing lifecycle matrix `memory-entry` stays the companion STM; `retired` is not terminal;
  `use` is a citation, not a state event; `revise` requires a `Former claim` line. Protocol
  commands are `use`, `verify`, `reverify`, `revise`, `retire`, `revive`; engine commands stay
  `list`, `index`, `check`, `sources`, `search`.
- The previous four-list-label plus single-`Evidence` shape is not accepted. The nine local entries
  are migrated; the old archive is untouched. The owner's size preference is unchanged:
  `max_entry_bytes` is a safety bound (default 8192), not a split rule.

## Rationale

- Four one-line answers cannot express a detailed event, a mechanism, rejected options or proof;
  sections owned by the kind can, while a shared engine keeps fields, lifecycle, evidence checks and
  views uniform.
- An evidence section would duplicate Examples/Why/Context/Consequences and compete with kind
  structure; an evidence role names where proof lives without adding a second content shape.
- A `Related` section overlaps inline links; `Former claim` is history, not a content section;
  `Prevents` is one admission-gate line. Keeping them out of the H2 layer leaves H2 entirely to
  kinds.
- Machine-readable contracts at registration let the engine reject an incomplete kind or source
  before any entry uses it; the engine stays fixed while kinds and sources grow.
- Keeping the frontmatter stable avoids a second migration of record metadata and preserves the
  existing index, views, citations and review clock.

## Consequences

- Kind manifests move to `schema = 2` with `sections`, `evidence_sections`, `adapter.py` and a
  README; source manifests move to `schema = 2` with descriptions.
- `memory_entry.py` parses the structured body, validates the primary kind's sections, runs source
  checks over evidence sections and validates inline links and sessions; `memory verify/revise/use`
  follow the new shape.
- The nine local entries are rewritten: each gets a `Prevents` line, the primary kind's sections
  with its proof inside them, and an inline link where related; all are re-verified. Existing
  `memory list` views and `uses.md` remain valid.
- `docs/reference/memory-protocol.md` owns the memory specifics; `tools/memory/README.md`, the
  memory-lifecycle skill and its entry reference describe the four kinds and evidence roles; tests
  cover structured bodies, primary kind ownership, options, evidence checks, inline links and
  rejected old shapes.
- ADR 0009's body/Evidence shape and ADR 0025's list-label body are superseded; ADR 0010's lifecycle
  and ADR 0011's citations remain the policy, now expressed through the protocol/STM pair.

## Revisit when

- a kind needs a section shape that cannot be expressed by its template, or a kind needs its own
  lifecycle (then it is a protocol, not a kind);
- a relation needs to be typed instead of a link;
- the four kinds stop covering a reusable claim the owner wants stored;
- evidence needs to be structured beyond text and a locator.
