# matrix: handoff
initial: pending

## States

- `pending` — the handoff is current and has no receipt yet.
- `acknowledged` — at least one successor has recorded a receipt; it is still current.
- `retired` — the handoff is no longer current; it is terminal.

## Events

- `acknowledge` — a session other than the writer appends a receipt.
- `retire` — any session retires the handoff with a reason.
- `supersede` — a new handoff replaces this one; the event text is the new handoff ID.

## Matrix

| state \ event | acknowledge | retire | supersede |
|---|---|---|---|
| pending (initial) | [session ≠ written_by, new receipt] acknowledge() → acknowledged | [reason] retire() → retired | [later handoff exists, target ≠ self] supersede(target) → retired |
| acknowledged | [new session ≠ written_by] acknowledge() — | [reason] retire() → retired | [later handoff exists, target ≠ self] supersede(target) → retired |
| retired (terminal) | ✗ | ✗ | ✗ |

## Guards

- `pending/acknowledge`, `acknowledged/acknowledge` — the caller is a workspace session other than `written_by` that has not already received this handoff; a duplicate acknowledgement by an existing recipient is an idempotent success that appends nothing.
- `pending/retire`, `acknowledged/retire` — the caller gives a non-empty reason; any workspace session may retire, including the writer and a session that has acknowledged it.
- `pending/supersede`, `acknowledged/supersede` — only `handoff new --supersedes HND…` emits this event, once for each named target while creating the replacement; the target exists as a handoff and its ID is later than the superseded handoff's ID.

## Invariants

- `pending` has no receipts, no terminal event and no `resolved_at`.
- `acknowledged` has at least one receipt, no terminal event and no `resolved_at`.
- `retired` has exactly one terminal event (`retire` or `supersede`) last in the Events block and a `resolved_at` equal to that event's time; receipts recorded before the terminal event remain part of the record.
- receipts are unique by session, never `written_by`, and precede the terminal event.
- a `supersede` event text is a handoff ID, never this handoff's own ID; its target exists and is a later handoff ID. The old handoff's terminal event is the only record of the replacement relation.
- `handoff new --supersedes` validates every named target before writing any record, then creates the new `pending` handoff and appends each `supersede` event under one state lock; unnamed current handoffs are untouched.
- a current handoff must be younger than `[tools.state].handoff_review_days` (default 7), measured from its ID time; `acknowledge` does not reset that clock. Age is a derived check result, not a state or event: a stale current handoff fails `state check`, and explicit `retire` or `supersede` resolves it. Nothing is retired automatically.
- receipts, terminal events and `resolved_at` agree with the Events log: event times are non-decreasing, state matches replay, and `resolved_at` matches the terminal event.
- a handoff never changes a task, and no task event changes a handoff.
- a new handoff is created in `pending` with no receipts; creation is not a matrix event.
- records carry no task reference or legacy fields; terminal events are real logged events, never compatibility flags.
