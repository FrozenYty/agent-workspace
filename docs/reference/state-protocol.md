# State protocol standard

State is the workspace's first protocol surface (the multi-protocol one). It owns
the command namespace, the generated views and the protocols that define record
types; it reads the check-owned session registry for `session` references but does
not own that registry. A tool that uses a state protocol is a client, not a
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
- `status_field = "<field>"`, the declared field that holds the lifecycle status
- `terminal_time = "<field>"` when the protocol has terminal states: a declared `timestamp` field
- `event_log = "<section>"` when the protocol has a generated append-only Events block
- `[[states]]` for every state, with `name` and `summary`
- `[[fields]]`, `[[sections]]`, `[[commands]]`, `[[publishes]]`, `[[subscribes]]`
- `requires_tool` when the protocol is relevant only while another tool is enabled
- `stm = "stm.md"` for the protocol matrix
- `surface_api = 1`

The manifest and the directory must agree. The state engine rejects a protocol
whose `protocol` value does not match its directory, or whose `surface` is not
`state`.

The engine knows only declared **roles**: `status_field`, `terminal` and
`terminal_time`; it never names a protocol, state, event verb or protocol-specific
field. Protocol meaning lives in the protocol's manifest, STM, module and README.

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

When the manifest declares `event_log`, the module also exports:

```text
EVENT_VERBS: tuple[str, ...]
replay(engine, record, events) -> list[str]
```

`EVENT_VERBS` is the protocol's event vocabulary. `replay()` applies that
protocol's guards and transitions to the parsed events and checks the resulting
state against the record. The engine never interprets a verb.

A view item is structured:

```text
section: str
order: tuple
status: str
id: str
title: str
time: str
```

The engine renders each nonempty section as a Markdown table, one row per item, using the shared
plain-text `lib.table_row`/`lib.table_cell` helper. For `current.md` the header is:

```markdown
| Status | ID | Title | Time |
|---|---|---|---|
```

and for `history.md` it is `| Status | ID | Title | Resolved |`. The view item keeps its six
fields; the row displays four: `status` plain, `id` in backticks, `title` escaped plain text
(never truncated), and `time` as the full RFC 3339 value. Item fields and presentation are governed by
[ADR 0039](../decisions/0039-state-views-are-compact-attention-ordered-indexes.md) and its
amendment [ADR 0051](../decisions/0051-generated-record-views-are-tables.md); the exact table
grammar is [view-format.md](view-format.md).

`time` is rendered with `lib.view_stamp` or `lib.view_id_stamp`: RFC 3339 with the
host offset, seconds present (see [time](time.md)). For `history` it is the
record's terminal time; for `current` it is the protocol's display time, named in
its README (ID time for open tasks and current handoffs; the latest
relevant event time for claimed/waiting tasks). `title` may fall back to the id. A protocol that
gives a record its own H1 uses it as the title, without a protocol prefix such as
`Handoff — `. Only a record without its own title uses its
subject. `status` is a display label chosen by the protocol; the lifecycle state
is separate. A history item should use its terminal state as the label; a current
item may use a derived label such as `claimed` or `waiting`.

There is no free-form detail: a view is an index, not a copy of the record.

## Views

`current.md` and `history.md` are generated projections, not records. The
engine writes them; protocols contribute sections and items.

- `current` contains active records; each nonempty section is a table with `Time`.
- `history` contains terminal records resolved within `[tools.state].history_days`; each
  nonempty section is a table with `Resolved`.
- `state read history --all` prints all terminal records.

A section with no rows is omitted; a view with no rows has no table (header and Counts only).
Section order, item order and Counts below are unchanged by the table presentation (ADR 0051).
The complete table grammar and cell rules are in [view-format.md](view-format.md).

The history header names the window and the number of terminal records in the
window and in total.

### View-owned order

Order belongs to the view; there is no global sort configuration (ADR 0029). Each
protocol's `view()` returns an `order` tuple and its README states the current and
history order. The engine only executes that order within the section.

The shared sorting philosophy is **attention first, age second for current; time
forward for history**:

1. **Needs a first hand** — no one has taken the next action yet: `open` tasks and `pending`
   handoffs.
2. **Blocked** — someone holds it, but it cannot progress: `waiting` tasks.
3. **In hand or received** — someone is progressing normally, or the item has
   already been received: `claimed` tasks, `acknowledged` handoffs.

Within the same attention class, the protocol's natural key orders records: state
records use ID ascending; an identity-scoped protocol uses its identity address
first, then ID. `history` is the audit timeline: terminal time ascending, then ID
ascending. (Identity's tenure views are outside the state protocol: its history projection sorts
by event `at`, then TEN ID, then event line order; the identity README owns that order.)

Each protocol owns its derivation: its README maps every current status to one of
these attention classes, names its natural key and states the time source of
current and history items. A new protocol must make that mapping explicit; it may
not invent an arbitrary order. Tests lock the order, and this page does not repeat
per-protocol tables.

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

A protocol with terminal states declares `terminal_time`, naming a field whose
type is `timestamp`. The field carries a local ISO 8601 timestamp with an offset.
A terminal record must have it; a non-terminal record must not. The engine uses
the declared role to filter `history` on the local calendar date:
`0 <= (today - resolved_date).days < history_days`. It never assumes a field named
`resolved_at`.

`timestamp` is a generic field type: every non-null value is validated as RFC 3339
by the state engine. Protocols do not repeat timestamp parsing for their fields;
`replay()` checks that the terminal time equals the terminal event's time.

## Event log

A generated `## Events` block is the append-only audit log for protocols that
declare `event_log = "<section>"`. The shared
[`eventlog.py`](../../tools/state/eventlog.py) layer owns the envelope only:

- the `<!-- generated by tools/state; do not edit -->` marker and one-event-per-line form;
- `- <RFC 3339> [<session>] <verb>[: <text>]` parsing and appending;
- valid, non-decreasing event times, actor sessions in the session registry and
  declared verbs;
- malformed lines are problems, never silently skipped.

The protocol owns the meaning:

- `EVENT_VERBS` declares its vocabulary;
- `replay(engine, record, events)` owns guards, transitions, reasons/evidence and
  text requirements, then requires the final state and terminal time to equal the
  frontmatter;
- protocol-specific rules (for example unique receipts) live in `replay()` and
  the protocol's checks.

The engine invokes the shared envelope check and the protocol's `replay()` for a
protocol that declares `event_log`. A protocol without an event log does not use
event sourcing. This layer is not the `publishes`/`subscribes` event bus and does
not interpret protocol verbs.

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
2. Write `protocol.toml`, `stm.md`, the module and its README. Declare the
   protocol's own fields, states, terminal states, `status_field`, and (when
   terminal) `terminal_time` as a `timestamp` field. Do not add protocol
   semantics to the engine.
3. If it has an event log, declare `event_log`, export `EVENT_VERBS`, implement
   `replay()`, and use the shared `eventlog.py` envelope/append helpers. Test
   every guard, every terminal path and replay mismatch.
4. If the protocol owns a tuning setting, export optional
   `config_problems(engine) -> list[str]`; the engine calls it once per protocol so invalid
   configuration fails `state check` even when the protocol has no records.
5. In the protocol README, state the semantics, current attention mapping and
   natural key, history order and display-time sources; maps protocol statuses to
   current attention classes here, not in central protocol tables.
6. For view output, return only `section`, `order`, `status`, `id`, `title` and
   `time`; keep item order protocol-owned and let the engine format/sort it.
7. Register the prefix in `config.toml`, add tests for transitions and refusals,
   and run `python tools/tools.py state check`, `state spec` and the full check.
8. Add a client in the tool that uses the protocol; the client does not
   register or implement a protocol.
