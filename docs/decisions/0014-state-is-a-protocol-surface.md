# 0014 — State is a protocol surface

- **Status:** Superseded
- **Date:** 2026-12-10
- **Supersedes:** —
- **Superseded by:** 0026

> The succession-client clause is superseded by
> [ADR 0053](0053-roles-hold-tenure-events.md): identity owns its tenure protocol, and state
> protocols are task and handoff only. The rest of this page remains historical as superseded by
> ADR 0026.

## Context

State had grown from a task list into a record surface with several record types.
Its directory still called every adapter a `kind`, its view was unbounded, and a
new identity-specific record would have added another special case to the state
tool.

The system needed a distinction between the surface, the protocols it owns, and
the tools that use those protocols. Identity is a client of a succession
protocol, not the provider of one.

## Decision

- State is the first protocol surface. It owns the command namespace, the
  session table and the generated views.
- Protocols live under `tools/state/protocols/<protocol>/` with
  `protocol.toml`, `stm.md` and a module.
- Every protocol declares its states, initial state, terminal states and status
  field; `stm.md` must agree with the manifest.
- A protocol contributes structured view items and a view-aware count; the
  engine formats `- [status] id — title · detail`.
- `current.md` shows active records; `history.md` shows terminal records
  resolved within `[tools.state].history_days`. `state read history --all`
  shows every terminal record. Counts are one line per protocol; current counts
  active records and history counts all terminal records.
- Every terminal record has `resolved_at`; non-terminal records do not.
- `succession` is a state protocol. Identity uses it; it does not implement or
  register it. `requires_tool = "identity"` hides the protocol when identity
  is disabled.
- `memory` and `tmp` keep `kinds`; they are not protocol surfaces.

## Rationale

- A protocol is a specification owned by the surface, not an artifact of its
  client; this keeps the dependency direction `identity → state`.
- A complete STM makes state changes reviewable instead of implicit in command
  handlers.
- A bounded history view keeps the orientation text usable without deleting the
  source records.
- `resolved_at` is required for a date window; the ID creation time is not the
  terminal time.

## Consequences

- Existing state records migrate from `kind` to `protocol` and from
  `kinds/` to `protocols/`.
- `task` and `handoff` gain `resolved_at`, `stm.md` and structured view items.
- `current.md` and `history.md` change their Counts and item lines.
- `state` gains `[tools.state].history_days` and `state read history --all`.
- `succession` is registered only when `[tools.identity].enabled` is true.

## Revisit when

- A second surface needs the same protocol mechanism, or a history window
  becomes insufficient without a data archive.
