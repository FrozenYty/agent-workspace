# 0015 — Identity is a lease over one persona

- **Status:** Superseded
- **Date:** 2026-12-10
- **Supersedes:** —
- **Superseded by:** 0053

> Superseded by [ADR 0053](0053-roles-hold-tenure-events.md): role charters, append-only tenure
> events and read-side routing replace the LSE lease ledger, the SUC succession protocol and
> takeover. This page remains historical evidence of the earlier decision.

## Context

The workspace needs a persistent session actor without turning identity into
state, memory, or a role library. The state protocol surface already owns
`succession`; identity must not duplicate it. A single mutable ledger would grow
without a bounded reading surface and would make concurrent transfers awkward.

## Decision

- Identity is an optional tool with one built-in card kind, `persona`.
- A card is `.agents/identity/entries/PER….md`; the file is the ID and the only
  frontmatter field is `kind`.
- No role templates ship. A role is content authored into a card, not a kind.
- A session holds at most one identity; an identity holds at most one session.
- A transfer is one append-only entry under `.agents/identity/leases/LSE….md`
  with `at`, `identity`, `from`, `to`, `succession` and `reason`. `at` carries
  microseconds so same-second transfers keep their order.
- `current.md` and `history.md` are generated views. Raw entries are never
  deleted; the history window is `[tools.identity].history_days`.
- The state `succession` protocol owns continuity. Identity records SUC IDs but
  does not import state. The fixed order is state accept, then identity assume.
- Identity is disabled in the public template. Enabling it also registers state
  succession; run both folds and both checks.

## Rationale

- One kind keeps the card schema honest; a second kind must wait for a real
  structural need rather than a role name.
- One file per transfer mirrors state entries, keeps diffs readable, and gives
  each transfer an ID without rewriting a growing table.
- A generated view is bounded; the raw lease entries remain the audit trail.
- Keeping succession in state preserves the dependency direction
  `identity → state`.

## Consequences

The identity tool stays small: one schema, one lease matrix, two views. A second
identity kind waits for a real structural need; role names are never promoted to
kinds. Lease history remains auditable without a single growing file.

## Revisit when

Revisit when a real non-persona identity type must be leased, when two sessions
must hold different faces of one identity, or when lease entries require
archival beyond a bounded view.
