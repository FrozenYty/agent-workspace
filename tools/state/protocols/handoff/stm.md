# matrix: handoff
initial: pending

## States

- `pending` — the handoff is current and has no receipt yet.
- `acknowledged` — at least one successor has recorded a receipt; it is still current.
- `retired` — the handoff is no longer current; it is terminal.

## Events

- `acknowledge` — a session other than the writer appends a receipt.
- `retire` — any session retires the handoff with a reason.

## Matrix

| state \ event | acknowledge | retire |
|---|---|---|
| pending (initial) | [session ≠ written_by, new receipt] acknowledge() → acknowledged | [reason] retire() → retired |
| acknowledged | [new session ≠ written_by] acknowledge() — | [reason] retire() → retired |
| retired (terminal) | ✗ | ✗ |

## Guards

- `pending/acknowledge`, `acknowledged/acknowledge` — the caller is a workspace session other than `written_by` that has not already received this handoff; a duplicate acknowledgement by an existing recipient is an idempotent success that appends nothing.
- `pending/retire`, `acknowledged/retire` — the caller gives a non-empty reason; any workspace session may retire, including the writer and a session that has acknowledged it.

## Invariants

- `pending` has no receipts, no retirement event and no `resolved_at`.
- `acknowledged` has at least one receipt, no retirement event and no `resolved_at`.
- `retired` has exactly one retirement event and a `resolved_at`; receipts recorded before retirement remain part of the record.
- receipts are unique by session, never `written_by`, and precede the retirement event.
- receipts and retirement are append-only events in the Events block; `state`, receipts and `resolved_at` agree with that log.
- a handoff never changes a task, and no task event changes a handoff.
- a new handoff is created in `pending` with no receipts; creation is not a matrix event.
- a migrated legacy record carrying `legacy_state` is terminal history with zero receipts and no modern retirement event; it is never a receipt.
