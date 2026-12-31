# Protocol standard

A **protocol** is a stateful record contract owned by a tool. It is not every tool's manifest: a
tool that owns records with states declares a protocol; a tool without a record lifecycle declares
`protocol = "none"`. Kinds, sources and field contracts are content or data schemas, not protocols;
they carry no STM.

The first protocol surface is [state](state-protocol.md); the second is
[memory](memory-protocol.md). `tmp` keeps kinds and owns no protocol.

## Tool posture

`tool.toml` declares where the tool's protocol lives:

```toml
protocol = "none"           # no record protocol: no protocol.toml, no stm.md, no protocols/
protocol = "protocol.toml"  # one protocol: root protocol.toml + root stm.md
protocol = "protocols"      # several protocols: protocols/<protocol>/protocol.toml + stm.md each
```

`stm` never appears in `tool.toml`. `stm` is only the companion matrix field inside a protocol
manifest (`stm = "stm.md"`); it is not a synonym for a protocol.

| Tool | Posture | Protocol(s) |
|---|---|---|
| handbook | `protocol.toml` | handbook-page |
| state | `protocols` | task, handoff |
| identity | `protocol.toml` | tenure |
| memory | `protocol.toml` | memory-entry |
| host, check, tmp, update | `none` | — |

A single-protocol tool needs no per-protocol module: its engine implements the protocol.
A multi-protocol surface gives each protocol a module under `protocols/<protocol>/`. Engine
commands stay in `tool.toml`; protocol commands live in `protocol.toml` and are exposed through
`extra_commands()`. Single-protocol commands are unprefixed; multi-protocol commands are namespaced
under the protocol.

## Protocol directory

```text
single protocol:
  tools/<tool>/protocol.toml
  tools/<tool>/stm.md

multi-protocol surface:
  tools/<tool>/protocols/<protocol>/protocol.toml
  tools/<tool>/protocols/<protocol>/stm.md
  tools/<tool>/protocols/<protocol>/<protocol>.py
```

Every protocol has exactly one matrix: `protocol.toml` declares `stm = "stm.md"` and the matrix
header names the protocol. There is **no protocol without an STM** and **no STM without a
protocol**; a stray `stm.md` or `protocol.toml` is a check failure. The protocol README states its
lifecycle, fields, record, commands, views and checks.

## Manifest

`protocol.toml` declares:

```toml
schema = 1
surface = "<tool>"
surface_api = 1
protocol = "<protocol-name>"
summary = "<one line>"
description = "<one paragraph>"
stm = "stm.md"

# exactly one of:
prefix = "<THREE UPPERCASE>"   # registered in config.toml
identity = "name"              # memory: the entry name is the identity

initial = "<state>"
terminal = []                  # may be empty; declared terminal states must match STM labels
status_field = "<field>"       # optional; if absent, state is derived and the README explains how
terminal_time = "<field>"      # with terminal states: the declared timestamp field of resolution
event_log = "<section>"        # optional generated append-only Events block

[[states]]
name = "<state>"
summary = "..."

[[fields]]                     # name, type, required, summary; enum fields carry values; timestamp fields are RFC 3339
[[sections]]                   # view, title; optional counts
[[commands]]                   # name, summary, params, mutates, requires_session; optional emits = ["<event>", ...]
```

Multi-protocol state adds `entry`, `depends`, `publishes`, `subscribes` and `requires_tool`; see
[state-protocol.md](state-protocol.md). Memory adds `kind_contract = 1` and `source_contract = 1`;
see [memory-protocol.md](memory-protocol.md).

Rules the checker enforces:

- `surface` matches the tool; `protocol` is lowercase kebab and matches its folder in a multi
  surface; `stm = "stm.md"` is present; summary and description are non-empty.
- `states` are unique and have summaries; `initial` is a state; `terminal` is a list of declared
  states that does not contain the initial state.
- `fields` are unique with a type, a boolean `required` and a summary; enum fields carry values;
  `status_field`, when declared, names a field.
- `terminal_time` is required when `terminal` is non-empty and must name a declared `timestamp`
  field; it is absent when the protocol has no terminal state. Terminal records carry that
  field, non-terminal records do not.
- `event_log`, when declared, names a generated append-only section. A state protocol with an
  `event_log` module declares its event verbs and a `replay()` function; the shared state
  event-log contract owns the envelope while the protocol owns the meaning and guards. Identity's
  tenure protocol also declares `event_log = "Events"`, but owns its role-level record envelope,
  event grammar and replay directly.
- `commands` are unique with a summary and valid parameter declarations; single-protocol protocol
  commands do not collide with engine commands.
- a command may declare `emits` as a list of unique non-empty event names; those names are events
  the command can log, not additional commands, and each must appear as a matrix column.
- `sections` are unique views with a title and optional counts string. An engine that renders
  sections orders them alphabetically by title; no numeric order is declared.
- exactly one of `prefix` or `identity = "name"` is declared; a prefix is registered in config.
- a single root protocol has no per-protocol module; a protocol in `protocols/` has an existing
  `entry` module.

## STM

Every protocol has `stm.md` next to its manifest. The matrix method and its file format are owned by
the [state-transition-matrix skill](../../.agents/skills/state-transition-matrix/SKILL.md). The
header carries the matrix name and initial state; states, events, guards and invariants are
explained around the table. The matrix has one row per state and one column per event; no cell is
blank; `(initial)` and `(terminal)` labels agree with the manifest.

A protocol's events are its state-changing commands, events a command declares in `emits`, or
subscribed events. A creation command (`new`) need not appear as an event column when it only
creates its own record; when it also changes another record's state, the emitted event (for example
handoff `new` emitting `supersede`) has the column and the command declares it in `emits`. Non-state
commands (`use`) and engine commands (`list`, `index`, `check`) need not appear as event columns. A
review clock or other invariant is a rule, not an automatic transition. Every event declared in
`emits` must have a column; STM-5 checks both directions.

A protocol may have no terminal state (identity's tenure, handbook's page, memory's entry); its
matrix then has no `(terminal)` labels. A single-component protocol with no transitions at all is
not a protocol: use `protocol = "none"`. Identity's tenure record follows the append-only
`Events`-log family but binds exactly one TEN record to each role; it is not a record per event.

## Views, ledgers and history

A protocol declares the generated views it contributes; the engine renders them and no hand edit is
accepted. Append-only core tables are not generated views: the workspace session registry is a
check-owned cross-area contract (ADR 0035), and memory's `uses.md` is memory-owned. Their
append-only history is reported as unverified where the run cannot prove it from the tree.
Memory's session recall checklists are working state, not append-only ledgers and not generated
views; memory owns and validates them. Generated views and ledgers are English. Presentation of
generated views follows the [view format](view-format.md): record inventory and index views are
tables; recall checklists, stable ledgers and command output keep their own layouts.

## Checks and rule IDs

Repository-level protocol checks live in `tools/check/checks/protocols.py` and `stm.py`; area rules
stay in the owning tool's `check(ctx)`. Families follow
[ADR 0004](../decisions/0004-invariant-families.md):

| Family | Owner |
|---|---|
| `PROTO-1` | every tool declares `protocol` with a valid value; `stm` is not a tool field |
| `PROTO-2` | protocol layout: paired manifest/STM, no orphans, no protocol files under `none` |
| `PROTO-3` | protocol manifest shape and registrations |
| `STM-1` | retired: the old tool-level `stm` declaration |
| `STM-2` | a declared STM file is missing |
| `STM-3` | matrix structure: header, states, events, table, guards, invariants |
| `STM-4` | manifest and matrix agree: name, states, initial, terminal |
| `STM-5` | an event column names no command, emitted event or subscribed event, or a declared emitted event has no column |

`memory`/`identity`/`handbook` add their own rule families and rules for their record areas.
`python tools/tools.py spec` and the tool READMEs expose the surface; check output cites the rule
ID. A green run reports what `HIST` could not verify from the tree.

## Adding or changing a protocol

1. Decide the tool's posture: `none`, one root protocol, or `protocols/`.
2. For a protocol, write `protocol.toml`, `stm.md`, its README and (only for `protocols/`) its
   module; declare its commands, fields, states, views and contracts.
3. Put engine commands in `tool.toml`; put protocol commands in `protocol.toml` and expose them
   with `extra_commands()`.
4. Run `python tools/tools.py check` and pytest; `spec` renders the resulting command surface.
5. Add a behavior test for every new branch that can fail.

A protocol is optional only when its tool is optional; disabling the tool removes its commands
and protocol registration, but leaves an authored area and its records in place. Records that
refer to a removed protocol may no longer parse; follow the owner README's `Disable and roll
back`. A disabled optional tool does not create a substitute or copy its data.
