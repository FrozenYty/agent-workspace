# succession — policy

A succession is a state-owned protocol message from one identity holder to the
next. The identity tool is a client; it does not implement or register the
protocol.

## Lifecycle

| State \ Event | accept | withdraw |
|---|---|---|
| **offered** | accept(session, synthesis) → accepted | withdraw(reason) → withdrawn |
| **accepted** | ✗ | ✗ |
| **withdrawn** | ✗ | ✗ |

`accept` requires a synthesis from a different session. `withdraw` requires the
writer and a reason. Accepted and withdrawn are terminal.

## Fields

| Field | Type | Meaning |
|---|---|---|
| `protocol` | string | always `succession` |
| `id` | id | `SUC…`; equals the filename |
| `identity` | string | the three-letter identity address this succession belongs to |
| `state` | enum | `offered`, `accepted`, `withdrawn` |
| `written_by` | session | the outgoing holder |
| `accepted_by` | session or null | the incoming holder |
| `synthesis` | string or null | the receiver's one-line restatement |
| `withdrawn_reason` | string or null | why the offer was withdrawn |
| `resolved_at` | timestamp or null | local ISO time when the offer became terminal |

## Body

    # Succession — <title>

    ## Why now
    ## Where the identity stands
    ## Next
    ## Will bite
    ## Evidence

The body is a handover brief, not a task summary. Sections are required and
must not contain fill placeholders.

## Commands

`new`, `accept`, `withdraw`. The protocol is registered only when
`[tools.identity].enabled` is true.

## View

Contributes the `Successions` section. `current.md` lists offered successions;
`history.md` lists accepted and withdrawn ones within the history window.
Current offers are ordered by `identity`, then ID ascending. History is ordered by
`resolved_at` ascending, then ID ascending.

The engine renders each item as a table row in the `Successions` section:
`Status | ID | Title | Time` for current and `Status | ID | Title | Resolved` for history, with
the ID in backticks, the title plain and the time at full RFC 3339. An offered succession uses its
ID time; an accepted or
withdrawn one uses `resolved_at`. The time is rendered by `lib.view_id_stamp`/`lib.view_stamp`;
the title is the H1 without `Succession — `. The engine owns the table format; see
[view-format](../../../../docs/reference/view-format.md).

## Checks

The engine contract plus: identity address, state-specific fields, exactly one
offered succession per identity, session references, body order and terminal
time.
