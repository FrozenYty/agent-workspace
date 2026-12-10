# matrix: memory-entry
initial: candidate

## States

- `candidate` — written but not yet verified; usable only as a claim.
- `verified` — checked with evidence and usable; review may become due.
- `retired` — kept for history but no longer active.

`retired` is not terminal: `revive` returns it to `candidate`.

## Events

- `verify` — a session verifies a candidate.
- `reverify` — a session re-verifies an already verified entry.
- `revise` — a verified body is revised; verification is cleared.
- `retire` — a candidate or verified entry is retired with a reason.
- `revive` — a retired entry returns to candidate.

`use` is a citation; it does not change state.

## Matrix

| state \ event | verify | reverify | revise | retire | revive |
|---|---|---|---|---|---|
| candidate (initial) | verify(session) → verified | ✗ | ✗ | [reason] retire() → retired | ✗ |
| verified | ✗ | reverify(session) — | [former claim] revise() → candidate | [reason] retire() → retired | ✗ |
| retired | ✗ | ✗ | ✗ | ✗ | revive() → candidate |

## Guards

- `candidate/verify`, `verified/reverify` — a session is present.
- `verified/revise` — the body contains a Former claim line.
- `candidate/retire`, `verified/retire` — a non-empty reason.
- `use` is allowed only while verified.

## Invariants

- `revise` clears `verified_on` and `verified_by`.
- `revive` clears retirement and verification, returning a candidate.
- retirement keeps the history of verification.
- `use` appends a citation to `uses.md`; it is not a state transition.
