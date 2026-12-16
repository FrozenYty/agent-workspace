# 0002 — State is a closure

- **Status:** Superseded
- **Date:** 2026-12-09
- **Supersedes:** —
- **Superseded by:** 0035

## Context

A session is short-lived and belongs to the host; work outlives it. Binding records to sessions
lost them when a session ended, and mapping personas to sessions drifted because a persona is a
lease held by the conversation, not workspace state.

## Decision

State is the closure of what is true now: records in `entries/`, the session ledger, and the two
generated views. Records are append-only and are never deleted; terminal records are kept and
moved to `history.md`. Record IDs are immutable; git is the audit trail. Every tracked file is
English.

The session ledger lists every session ever seen (`session`, `first_seen`) and is the closed
world for session references. It has no assistant column: persona selection is a conversation
lease, not workspace state.

## Rationale

- Work continuity must not depend on a host's session lifetime or deletion policy.
- Keeping terminal records costs a line in a generated view and buys traceability forever.
- A ledger of sessions is a fact; a persona mapping is a lease that drifts.

## Consequences

- Terminal work remains traceable without a second archive.
- The ledger grows forever; that is intended.
- A session id that never registered is a check failure, not a silent unknown.

## Revisit when

- The host exposes a durable, authoritative session registry that makes the ledger redundant,
  or a retention rule requires deleting records.
