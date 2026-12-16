# handoff — policy

A handoff is a message from one session to the next about one task: why the session stopped,
what the successor should do first, and what will bite. Handoffs are never deleted.

## Lifecycle

| State \ Event | claim | dismiss |
|---|---|---|
| **pending** | claim(session) → claimed | dismiss(reason) → dismissed |
| **claimed** | / | ✗ |
| **dismissed** | ✗ | / |

`claim` is usually applied by the task protocol when a task is claimed; `dismiss` retires a pending
handoff that will not be picked up, for example when the task becomes void.

## Fields

| Field | Type | Meaning |
|---|---|---|
| `protocol` | string | always `handoff`; first frontmatter field |
| `id` | id | `HND…`; equals the filename |
| `task` | id | the task this handoff belongs to |
| `state` | enum | `pending`, `claimed`, `dismissed` |
| `written_by` | session | the host session that wrote it |
| `claimed_by` | session or null | the session that took it over |
| `dismissed_reason` | string or null | why a pending handoff was retired |
| `resolved_at` | timestamp or null | local ISO time when the handoff became terminal |

`state` and `claimed_by` must agree: pending means null, claimed means a session, dismissed
means null.

## Record

    protocol: handoff
    id: HND…
    task: TSK…
    state: pending
    written_by: session-…
    claimed_by: null
    dismissed_reason: null
    resolved_at: null
    ---
    # Handoff — <title>

    ## Why now
    ## Where it stands
    ## Next
    ## Will bite
    ## Evidence

The five sections are required and non-empty. The H1 is a one-line title, not the task subject.
A handoff carries no Events block: its history is the claim and dismissal events recorded by
the protocols that apply them.

## Commands

`new`, `claim`, `dismiss`. `dismiss` takes a reason. `claim` is normally called by the task protocol,
not by a session directly.

## Events

Publishes `handoff.claimed` and `handoff.dismissed`. Subscribes to `task.claimed` and `task.void`.
On `task.claimed`, every pending handoff of that task becomes claimed by the same session; on
`task.void`, every pending handoff becomes dismissed.

## View

Contributes the `Handoffs` section. `current.md` lists, per task, only the newest pending
handoff: a new handoff replaces an older one as the current intent, while both records stay in
`entries/`. `history.md` lists claimed and dismissed handoffs.

The title is the handoff's own H1 without the `Handoff — ` prefix; a missing title falls back to
the id. The task relation stays in the record, not in the line. Current detail carries
`written_by` and the id time; history detail carries the resolution time.

## Checks

The engine contract plus: `task` resolves to an unfinished task for a pending handoff; `state`
and `claimed_by` agree; the five sections are non-empty; the H1 starts with `Handoff — `;
`written_by` and `claimed_by` resolve to the workspace session registry.
