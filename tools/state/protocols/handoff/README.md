# handoff — policy

A handoff is an independent continuation checkpoint written at a session boundary: why the session
stopped, what is true now, what the successor should do first, what will bite, and what evidence
supports it. A handoff is not a task: it has no owner, no claim and no task reference, and it grants
no execution ownership. Handoffs are never deleted.

## Lifecycle

| State \ Event | acknowledge | retire | supersede |
|---|---|---|---|
| **pending** | acknowledge(session) → acknowledged | retire(reason) → retired | supersede(new) → retired |
| **acknowledged** | [new session] acknowledge() — | retire(reason) → retired | supersede(new) → retired |
| **retired** | ✗ | ✗ | ✗ |

- `pending` is current and has no receipt yet.
- `acknowledged` has at least one receipt and is still current. A first receipt moves the record
  from `pending` to `acknowledged`; later receipts from other sessions leave the state
  `acknowledged`.
- `retired` is terminal and no longer current. It does not mean the work ended; task outcomes live
  on tasks. Receipts recorded before the terminal event remain part of the record.
- `acknowledge` records a receipt for the calling session. The session must not be `written_by` and
  must not already have a receipt. A duplicate acknowledgement by an existing recipient is an
  idempotent success that appends nothing. A writer can never acknowledge its own handoff.
- `retire` requires a non-empty reason and may be called by any workspace session from `pending` or
  `acknowledged`, including the writer and a session that has acknowledged it. It records the actor,
  reason and time.
- `supersede` marks a current handoff as replaced by a newly written one. It is not a standalone
  command: `handoff new --title … --supersedes HND…` creates the replacement as `pending` and, in the
  same state-locked operation, appends a `supersede: <new-id>` event to every named current handoff.
  The event records the actor and time; the old handoff becomes `retired` with `resolved_at` equal
  to that event time. The replacement relation lives only in the old record's event; the new record
  carries no `supersedes` field and no task reference.
- `handoff new --supersedes` may be repeated to replace several current handoffs with one new
  checkpoint. Each named target must exist as a handoff, be `pending` or `acknowledged`, and have an
  ID earlier than the new handoff's ID. A retired or unknown target, a malformed or repeated option,
  or a non-handoff ID refuses the command before any record is written. Unnamed current handoffs
  are untouched: independent continuation branches continue to coexist, and no handoff is retired
  or superseded automatically.
- `retire` and `supersede` are the two terminal events; a retired handoff has exactly one of them,
  last in its Events block, and accepts no later receipt or terminal event.
- `[tools.state].handoff_review_days` (default 7) is the review window and must be a positive
  integer; an invalid value fails `state check` with `DECL-1`. A current handoff is due for review
  once its ID time is at least that many days old. `state check` reports `BEHAVE-4` and exits 1
  until the handoff is explicitly retired or superseded by a fresh one. `acknowledge` is a receipt,
  not a review, and does not reset the clock. The check never changes state: there is no automatic
  retirement and no `stale` state.
- A handoff with no successor action (for example, a release summary whose record is complete) is
  closed with `retire`, not left pending. A continuation with a real next action stays current
  within the review window and is replaced when a fresh checkpoint supersedes it.
- Acknowledging confers no task ownership, no claim and no authority. It is not required before
  claiming a task or retiring a handoff.
- Multiple handoffs may be `pending` or `acknowledged` at once. Every current handoff is shown in
  `current.md`.

Receipts and terminal events are append-only events in the generated `Events` block, like task
actions:

    - <RFC 3339 timestamp> [<session>] acknowledge
    - <RFC 3339 timestamp> [<session>] retire: <reason>
    - <RFC 3339 timestamp> [<session>] supersede: <new-handoff-id>

No protocol event publishes or subscribes between task and handoff. A handoff record never affects
a task, and a task transition never reads or changes a handoff.

The Events block uses the shared state event-log contract: its marker, line envelope, timestamps,
session actors and ordering are validated generically, while this protocol owns its verbs and
`replay()` rules. Handoff state is rebuilt from receipts and terminal events; there is no separate
compatibility path.

## Fields

| Field | Type | Meaning |
|---|---|---|
| `protocol` | string | always `handoff`; first frontmatter field |
| `id` | id | `HND…`; equals the filename |
| `state` | enum | `pending`, `acknowledged`, `retired` |
| `written_by` | session | the host session that wrote it |
| `resolved_at` | timestamp or null | local time when the handoff stopped being current; declared as `terminal_time` |

There is no `task`, `tasks`, `claimed_by`, `dismissed_reason`, `supersedes` or `legacy_*` field.
`state`, receipts and `resolved_at` must agree with the Events block:

- pending: zero receipts, no terminal event, `resolved_at` null;
- acknowledged: at least one receipt, no terminal event, `resolved_at` null;
- retired: one terminal event (`retire` or `supersede`) and `resolved_at`; receipts before the
  terminal event may remain.
- Event times are non-decreasing, and a terminal event's `resolved_at` equals its event time.
- A `supersede` event names another handoff ID that is not its own and is later than the superseded
  handoff's ID; the target must exist as a handoff.

## Record

    protocol: handoff
    id: HND…
    state: pending
    written_by: session-…
    resolved_at: null
    ---
    # Handoff — <title>

    ## Why now
    ## Where it stands
    ## Next
    ## Will bite
    ## Evidence
    ## Events
    <!-- generated by tools/state; do not edit -->

The five authored sections are required and non-empty; the H1 is a one-line title, not a task
subject. `Events` is generated, last, and only the tool writes it.

## Commands

`new`, `acknowledge`, `retire`. `new` takes `--title` and no task ID; it also accepts repeatable
`--supersedes HND…` to replace current handoffs with the new one. `acknowledge` takes one handoff
ID. `retire` takes one handoff ID and `--reason`. There is no `claim`, `dismiss` or standalone
`supersede` command.

## Concurrency

State mutations run under the host lock at `tmp/cache/state/state.lock`; the engine covers the
handler and the following fold. This serializes receipt appends, retirement, supersession and
handoff creation with other state writes, so two sessions acknowledging one handoff cannot lose a
receipt and two sessions superseding the same handoff cannot both replace it. `tmp cache clean state`
removes the lock file; a later command recreates it.

## View

Contributes the `Handoffs` section. `current.md` lists every pending or acknowledged handoff; there
is no per-task grouping and no newest-only selection. `pending` comes before `acknowledged`, then
ID ascending. `history.md` lists every retired handoff by `resolved_at` ascending, then ID
ascending.

The engine renders each item as a table row in the `Handoffs` section: `Status | ID | Title | Time`
for current and `Status | ID | Title | Resolved` for history, with the ID in backticks, the title
plain and the time at full RFC 3339. A current handoff uses its ID time; a retired one uses
`resolved_at`, both rendered by `lib.view_id_stamp`/`lib.view_stamp`. The title is the handoff's
own H1 without `Handoff — `; a missing title falls back to the id. The engine owns the table
format; see [view-format](../../../../docs/reference/view-format.md).

## Checks

The engine contract plus: the five authored sections and Events block exist; the H1 starts with
`Handoff — `; the shared event envelope and `replay()` verify every state, receipt and terminal
event against the matrix and Events log; receipt sessions are unique and never `written_by`; all
event sessions and `written_by` resolve to the session registry; the handoff ID is an HND ID whose
timestamp is a valid UTC instant; a `supersede` event's target is a later existing handoff and never
itself; a current handoff at least `handoff_review_days` old fails the review check; an invalid
`handoff_review_days` setting fails `DECL-1`; no task reference, task state or `legacy_*` field is
accepted.
