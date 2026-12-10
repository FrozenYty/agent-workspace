# matrix: handoff
initial: pending

## States

- `pending` — the handoff waits for a successor.
- `claimed` — a successor has taken the handoff.
- `dismissed` — the handoff was retired with a reason.

## Events

- `claim` — a successor session takes the pending handoff.
- `dismiss` — the writer retires a pending handoff with a reason.

## Matrix

| state \ event | claim | dismiss |
|---|---|---|
| pending (initial) | [session ≠ written_by] claim() → claimed | [session = written_by, reason] dismiss() → dismissed |
| claimed (terminal) | ✗ | ✗ |
| dismissed (terminal) | ✗ | ✗ |

## Guards

- `pending/claim` — the claimant is not the writer.
- `pending/dismiss` — the caller is the writer and gives a reason.

## Invariants

- a pending handoff has no `claimed_by` and no `resolved_at`.
- claimed and dismissed are terminal; a new handoff is a new record.
- a task claim may apply the pending handoff through the task event.
