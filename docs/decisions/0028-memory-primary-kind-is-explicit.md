# 0028 — Memory primary kind is explicit

- **Status:** Accepted
- **Date:** 2026-12-15
- **Supersedes:** 0027
- **Superseded by:** —

## Context

ADR 0027 gave memory entries a kind-owned body, but kept the eight frontmatter fields unchanged:
the primary kind was the first value of `kinds`, later values were tags, and every kind carried a
`tag` field. That made `kinds` both a display order and a role assignment. The owner wanted
secondary kinds to be genuine labels only, while `kinds` stays strictly in kind order so entries
and views read uniformly. A positional convention cannot express "the primary kind is concept even
though warning sorts first", and the `tag` field had no behaviour of its own.

## Decision

- Memory frontmatter has nine fields, with `primary_kind` immediately after `kinds`:
  `kinds, primary_kind, status, source, triggers, verified_on, verified_by, retired_on,
  retired_reason`.
- `kinds` lists every kind of the entry in strict kind order, without repeats. `primary_kind` is
  required, must be a registered kind, and must be one of `kinds`.
- `primary_kind` owns the body sections, the `evidence_sections`, the source checks and the kind
  adapter. Every other value in `kinds` is a tag only: it is displayed in `[kinds]` by kind order
  and does not run its adapter or change the body rules.
- Kind manifests have no `tag` field. The contract is `schema = 2`, `surface = "memory"`,
  `surface_api = 1`, `kind_contract = 1`, identity/order/summary/description/use_when,
  `entry = "adapter.py"`, sections, evidence sections, adapter and README. The four core kinds stay
  the template set; an instance may register additional kinds under the single root
  `tools/memory/kinds/` without changing the engine.
- The source contract, evidence-role design and four core kinds from ADR 0027 remain in force.
- The nine local entries gain `primary_kind`; their kinds remain in kind order, and their existing
  primary kind becomes the explicit value. `memory index`, `memory check`, `memory verify` and
  adapters read `primary_kind`, never `kinds[0]`.

## Rationale

- Role and order are different facts: one fact should not be encoded twice. Explicit
  `primary_kind` lets order stay a single uniform rule while the owning kind remains unambiguous.
- Tags that run validators would be hidden rules; making secondary kinds labels only keeps the
  contract honest. The `tag` manifest field carried no behaviour and duplicated the kind name.
- A single registered root plus a contract lets an instance add a kind without editing the fixed
  engine, while non-compliant kinds still fail at load time.

## Consequences

- ADR 0027 is superseded where it fixed eight fields, primary-first `kinds`, and the `tag` field;
  its kind/source contracts and evidence-role design remain in force.
- `primary_kind` is validated for presence, registration and membership in `kinds`; `kinds` still
  fails when unsorted, repeated, unknown or empty. Only the primary kind's adapter runs.
- The protocol manifest, `memory_entry.FIELDS`, authoring reference, skill, README and tests carry
  the nine-field shape. Spec output no longer exposes a `tag`.

## Revisit when

- an entry has two different primary bodies rather than one primary kind plus tags;
- a secondary kind needs its own validation or state (then it is a primary kind or a protocol);
- kind order no longer serves discovery, so explicit display positions would be needed.
