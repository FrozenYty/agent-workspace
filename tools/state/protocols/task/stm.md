# matrix: task
initial: open

## States

- `open` — the task is unresolved; it may be unclaimed, claimed or waiting.
- `done` — the task finished with recorded checked evidence.
- `void` — the task was cancelled with a reason.

## Events

- `claim` — the current session takes an unclaimed task.
- `yield` — the holder releases its claim; waiting remains a task condition.
- `adopt` — another session takes over a held task with a reason; waiting remains.
- `wait` — the holder records or replaces what the task waits for.
- `wake` — the holder clears the waiting text.
- `finish` — the holder records the check that passed and finishes.
- `cancel` — the holder cancels with a reason.
- `reopen` — any session returns a terminal task to open with a reason.
- `note` — any session appends an observation without changing state.

## Matrix

| state \ event | claim | yield | adopt | wait | wake | finish | cancel | reopen | note |
|---|---|---|---|---|---|---|---|---|---|
| open (initial) | [unclaimed] claim() → open | [holder] yield() → open | [other holder, reason] adopt() → open | [holder, text] wait() → open | [holder, waiting] wake() → open | [holder, check] finish() → done | [holder, reason] cancel() → void | ✗ | note() — |
| done (terminal) | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | [reason] reopen() → open | note() — |
| void (terminal) | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | [reason] reopen() → open | note() — |

## Guards

- `open/claim` — the task is unclaimed.
- `open/yield` — the caller holds the task.
- `open/adopt` — the task is claimed by another session, and the caller gives a non-empty reason.
- `open/wait` — the caller holds the task and gives non-empty waiting text; a repeat replaces the text.
- `open/wake` — the caller holds the task and it is waiting.
- `open/finish` — the caller holds the task; the check records `what ran -> what came back`.
- `open/cancel` — the caller holds the task and gives a non-empty reason.
- `done/reopen`, `void/reopen` — any session gives a non-empty reason.
- `note` — any session gives non-empty text; it never changes state.

## Invariants

- a terminal task has no claim and no waiting text; `resolved_at` exists only in a terminal task.
- `progress`, `claimed_by`, `waiting_for` and `resolved_at` are rebuilt exactly from the Events; `resolved_at` equals the terminal event's time.
- waiting is a task-level condition: it may exist without a holder, survives `yield` and `adopt`, `wait` replaces its text, and only a holder may set or clear it.
- only the holder changes progress, claim or waiting; `adopt` requires another holder; `note` is an observation by any session.
- `note` never changes progress, claim or waiting; `reopen` clears claim, waiting and `resolved_at`.
- a new task is created in `open`; creation is not a matrix event; the Events log begins with `new`.
- the Events block follows the shared state event-log envelope and replay; the protocol owns its verbs and guards.
- a handoff never changes a task; task transitions never read or change a handoff.
