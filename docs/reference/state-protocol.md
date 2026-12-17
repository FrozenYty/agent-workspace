# State protocol standard

State is the workspace's first protocol surface (the multi-protocol one). It owns
the command namespace, the session table, the generated views and the protocols
that define record types. A tool that uses a state protocol is a client, not a
provider. The general protocol contract (tool posture, manifest/STM pairing,
single vs multi surfaces, rule IDs) lives in [protocol.md](protocol.md); this page
owns the state-specific rules.

## Protocol directory

```text
tools/state/protocols/<protocol>/
├── protocol.toml
├── stm.md
└── <protocol>.py
```

`protocol` is one lowercase noun. It matches the directory name. No hyphen,
underscore or dot is used in the protocol name.

## Manifest

`protocol.toml` declares:

- `schema = 1`
- `surface = "state"`
- `protocol = "<protocol>"`
- `prefix = "<THREE UPPERCASE>"`, registered in `config.toml`
- `entry = "<protocol>.py"`
- `initial = "<state>"`
- `terminal = ["<state>", ...]`
- `[[states]]` for every state, with `name` and `summary`
- `[[fields]]`, `[[sections]]`, `[[commands]]`, `[[publishes]]`, `[[subscribes]]`
- `requires_tool` when the protocol is relevant only while another tool is enabled
- `stm = "stm.md"` for the protocol matrix
- `surface_api = 1`

The manifest and the directory must agree. The state engine rejects a protocol
whose `protocol` value does not match its directory, or whose `surface` is not
`state`.

`tools/state/tool.toml` declares `protocol = "protocols"`; `stm` is not a tool
field. Every state protocol has exactly one companion `stm.md`, and the protocol
manifest names it. `stm.md` is the protocol's matrix, not a synonym for the
protocol.

## STM

Every protocol has `stm.md` next to the manifest. The matrix method and its
file-format resource are owned by the
[state-transition-matrix skill](../../.agents/skills/state-transition-matrix/SKILL.md):
the header carries the matrix name and initial state; states, events, guards and
invariants are explained around the table.

```text
# matrix: <protocol>
initial: <state>

## States
## Events
## Matrix
| state \ event | <event> |
...
## Guards
## Invariants
```

Rules:

- The table has one row per state and one column per event.
- No cell is blank. Every cell is a transition, an internal action, `/` or `✗`.
- `(initial)` and `(terminal)` are explicit in the row labels.
- The state set in `stm.md` equals the `[[states]]` set in `protocol.toml`.
- The manifest `initial` and `terminal` lists match the labels in `stm.md`.
- A protocol check reads the manifest and rejects a missing or mismatched STM.

## Module interface

The state engine loads the module named by `entry`. It requires:

```text
load(path, fields, body) -> record
view(engine, records, view, now) -> list[item]
problems(engine, record) -> list[str]
handle(engine, verb, argv) -> list[event]
```

Optional:

```text
apply(engine, event) -> None
count(engine, records, view) -> int
```

A view item is structured:

```text
section: str
order: tuple
status: str
id: str
title: str
time: str
```

The engine formats every item as one line:

```text
- [status] id — title · time
```

`time` is rendered with `lib.view_stamp` or `lib.view_id_stamp`: RFC 3339 with the
host offset, seconds present (see [time](time.md)). For `history` it is
`resolved_at`; for `current` it is the protocol's display time, named in its
README (ID time for open tasks and current handoffs/successions; the latest
relevant event time for claimed/waiting tasks). `title` may fall back to the id. A protocol that
gives a record its own H1 uses it as the title, without a protocol prefix such as
`Handoff — ` or `Succession — `. Only a record without its own title uses its
subject. `status` is a display label chosen by the protocol; the lifecycle state
is separate. A history item should use its terminal state as the label; a current
item may use a derived label such as `claimed` or `waiting`.

There is no free-form detail: a view is an index, not a copy of the record.

## Views

`current.md` and `history.md` are generated projections, not records. The
engine writes them; protocols contribute sections and items.

- `current` contains active records.
- `history` contains terminal records resolved within `[tools.state].history_days`.
- `state read history --all` prints all terminal records.

The history header names the window and the number of terminal records in the
window and in total.

### View-owned order

Order belongs to the view; there is no global sort configuration (ADR 0029). Each
protocol's `view()` returns an `order` tuple and its README states the current and
history order. The engine only executes that order within the section.

The shared sorting philosophy is **attention first, age second for current; time
forward for history**:

1. **Needs a first hand** — no one has taken the next action yet: `open` tasks,
   `pending` handoffs, `offered` successions.
2. **Blocked** — someone holds it, but it cannot progress: `waiting` tasks.
3. **In hand or received** — someone is progressing normally, or the item has
   already been received: `claimed` tasks, `acknowledged` handoffs.

Within the same attention class, the protocol's natural key orders records: state
records use ID ascending; an identity-scoped protocol uses its identity address
first, then ID. `history` is the audit timeline: `resolved_at` ascending, then ID
ascending. The mappings are:

| Protocol | `current` order | `history` order |
|---|---|---|
| task | `open → waiting → claimed`; then ID | `resolved_at`, then ID |
| handoff | `pending → acknowledged`; then ID | `resolved_at`, then ID |
| succession | `identity`, then ID | `resolved_at`, then ID |

A new protocol maps each current status to an attention class and chooses its
natural key; it may not invent an arbitrary order. Its README records the mapping
and the tests lock it.

### Section order

State view sections are ordered alphabetically by section title. Counts follow the
same order. Section order is shared view structure, unlike item order, which stays
with the protocol; `[[sections]]` therefore has `view`, `title` and optional
`counts`, with no numeric order.

## Counts

Counts are one line per protocol, in the same order as the sections:

```text
## Counts
- Handoffs: 3
- Tasks: 12
```

The values describe the view:

- `current`: number of active records for that protocol.
- `history`: number of terminal records total, not just the window.

The history header separately reports how many terminal records are shown in
the window. A protocol's `count()` receives the view name and must implement
the two values.

## Terminal time

Every protocol with terminal states has a `resolved_at` field. It is a local
ISO 8601 timestamp with an offset. A terminal record must have it; a
non-terminal record must not. `history` filters on its local calendar date:
`0 <= (today - resolved_date).days < history_days`.

## Session table

`.agents/sessions.md` is a check-owned cross-area workspace registry, not a state area or protocol:

```text
| session | first_seen |
```

It is the roll of sessions that have performed a `requires_session` command, appended by the
kernel under the host lock in `first_seen` order; existing rows are never reordered. It is
referenced by protocol fields of type `session`. `check` validates its shape, uniqueness,
timestamps and order with the `LEDGER` rules; state reads it only to resolve its own `REF-1`
references. There is no `state sessions` command; read the file directly.

## Write lock

Mutating state protocol commands and their following fold are serialized by the host lock at
`tmp/cache/state/state.lock`; `state read`, `state fold` and state checks take the same lock. The
atomic record write alone does not protect a read-modify-write sequence, such as two sessions
acknowledging one handoff. Do not clean the `state` cache while a state command is running; `tmp
cache clean state` removes the lock and a later state command recreates it.

## Adding a protocol

1. Create `tools/state/protocols/<protocol>/`.
2. Write `protocol.toml`, `stm.md` and the module.
3. Register the prefix in `config.toml`.
4. Run `python tools/tools.py state check` and `python tools/tools.py state spec`.
5. Add a client in the tool that uses the protocol; the client does not
   register or implement a protocol.
