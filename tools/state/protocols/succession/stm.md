# matrix: succession
initial: offered

## States

- `offered` — the outgoing holder offered the succession.
- `accepted` — the incoming holder accepted it and gave a synthesis.
- `withdrawn` — the outgoing holder withdrew the offer with a reason.

## Events

- `accept` — a different session accepts the offer with a synthesis.
- `withdraw` — the writer withdraws the offer with a reason.

## Matrix

| state \ event | accept | withdraw |
|---|---|---|
| offered (initial) | [session ≠ written_by, synthesis] accept() → accepted | [session = written_by, reason] withdraw() → withdrawn |
| accepted (terminal) | ✗ | ✗ |
| withdrawn (terminal) | ✗ | ✗ |

## Guards

- `offered/accept` — the accepting session is not the writer and gives a synthesis.
- `offered/withdraw` — the caller is the writer and gives a reason.

## Invariants

- an offered succession has no `accepted_by`, `synthesis`, `withdrawn_reason` or `resolved_at`.
- an accepted succession has `accepted_by` and `synthesis`.
- a withdrawn succession has `withdrawn_reason`.
- one identity has at most one offered succession.
