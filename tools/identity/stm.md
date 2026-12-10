# matrix: lease
initial: dormant

## States

- `dormant` — no session holds the identity.
- `active` — exactly one session holds the identity.

## Events

- `assume` — a session takes a dormant identity.
- `release` — the holder releases it with a succession.
- `takeover` — another session replaces the active holder.

## Matrix

| state \ event | assume | release | takeover |
|---|---|---|---|
| dormant (initial) | [session unbound, succession?] assume(session) → active | ✗ | ✗ |
| active | ✗ | [caller = holder, succession] release() → dormant | [caller ≠ holder, caller unbound, reason] takeover() → active |

## Guards

- `dormant/assume` — the session is unbound; a former release requires its succession.
- `active/release` — the caller is the holder and names a succession.
- `active/takeover` — the caller is a different, unbound session and gives a reason.

## Invariants

- one active session per identity.
- one active identity per session.
- release always names a succession.
- lease entries are append-only.

## Notes

- the first assume carries no succession.
- takeover succession is a recovery hint, not a requirement.
