# matrix: task
initial: open

## States

- `open` — the task is ready to work on.
- `done` — the task finished with recorded evidence.
- `void` — the task was cancelled with a reason.

## Events

- `claim` — the current session takes an unclaimed task.
- `yield` — the holder releases its claim.
- `adopt` — a session takes over another session's claim with a reason.
- `wait` — the holder records what the task waits for.
- `wake` — the holder clears the waiting text.
- `finish` — the holder records the check that passed and finishes.
- `cancel` — the holder cancels with a reason.
- `reopen` — a terminal task returns to open with a reason.
- `note` — the holder appends a note without changing progress.

## Matrix

| state \ event | claim | yield | adopt | wait | wake | finish | cancel | reopen | note |
|---|---|---|---|---|---|---|---|---|---|
| open (initial) | [unclaimed] claim() → open | [holder] yield() → open | [claimed] adopt() → open | [holder] wait() → open | [holder, waiting] wake() → open | [holder, check] finish() → done | [holder, reason] cancel() → void | ✗ | note() — |
| done (terminal) | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | [reason] reopen() → open | note() — |
| void (terminal) | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | [reason] reopen() → open | note() — |

## Guards

- `open/claim` — the task is unclaimed.
- `open/yield`, `open/wait`, `open/wake`, `open/finish`, `open/cancel` — the caller holds the task.
- `open/adopt` — the task is claimed by another session.
- `open/wake` — the task is waiting.
- `open/finish` — the check records `what ran -> what came back`.
- `done/reopen`, `void/reopen` — a non-empty reason.

## Invariants

- a terminal task has no claim and no waiting text.
- `claimed_by` and `waiting_for` agree with the latest Events line.
- `note` never changes progress.
- a new task is created in `open`; creation is not a matrix event.
- a handoff never changes a task; task transitions never read or change a handoff.
