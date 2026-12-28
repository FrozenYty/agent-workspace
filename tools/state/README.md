# state — tool, the workspace's record area

State owns what is true now and what was true before: records and the two generated views. The
workspace-wide session registry is a check-owned cross-area contract that state reads for its
session references; it is not a state area. State owns no decisions, no memory, and no assistants.
Records are append-only and are never deleted; git is the audit trail; every tracked file is
English.

## Start

`state read` is startup step 10: run `python tools/tools.py state read` at Start. Read the
generated `current.md` view and any active hand-off before writing or claiming work; the
[handoff protocol](protocols/handoff/README.md) owns the four-question continuation contract.
Current handoffs are subject to a review clock: one at least `[tools.state].handoff_review_days`
(default 7; it must be a positive integer, and an invalid value fails `state check`) old fails
`state check` until it is explicitly closed. Triage current handoffs at Start and before Finish:
retire one that has no successor action, or write a fresh checkpoint with
`handoff new --title … --supersedes HND…` to replace it. `acknowledge` records a receipt and does
not reset the clock; nothing is retired automatically.
Run `state read` again before acting on records that may have changed since the startup read.
The command is read-only, takes an optional `view` value (`current` by default, or `history`) and
`--all`, and never edits a view. A failed startup step is reported to the owner and followed in
this README; do not skip it or claim success. The generated `startup` view owns the order; this
README owns the procedure. Startup is the pre-work phase; state declares no `finish_order` and
has no finish step. `state check` runs through the aggregate `check` at finish step 10, while
`state fold` and the protocol commands are task or administrative mutations and are never phase
steps. See the [Start and finish lifecycle](../../docs/reference/lifecycle.md).

## Shape

    tools/state/
      tool.toml           protocol = "protocols"; the tool's static commands
      state.py            HANDLERS, extra_commands(), check()
      eventlog.py         shared Events envelope, append and replay contract
      protocols/<protocol>/       one directory per record protocol
        protocol.toml         manifest: fields, sections, commands, events
        stm.md                the complete state-transition matrix
        <protocol>.py         load / view / problems / handlers
        README.md         the protocol's own policy

The engine is fixed. Protocols are discovered; the engine never names one. State is the first
protocol surface; the general protocol/STM pairing rules are in
[`docs/reference/protocol.md`](../../docs/reference/protocol.md).

The engine knows only declared roles: `status_field`, `terminal`, `terminal_time` and
`event_log`. Protocol meaning — states, events, guards, view order/time and checks — stays in
the protocol's manifest, STM, module and README. A terminal protocol declares its terminal time
as a `timestamp` field; an event-log protocol declares `EVENT_VERBS` and `replay()` and gets the
shared event envelope checks from `eventlog.py`.

## Session registry

`.agents/sessions.md` is the workspace-wide session registry. It is a check-owned cross-area
contract, not a state area; see
[ADR 0035](../../docs/decisions/0035-session-registry-is-a-check-owned-contract.md). The kernel
writes one row on a session's first `requires_session` command under the host lock at
`tmp/cache/kernel/sessions.lock`; check owns and validates the registry (`LEDGER-*`). State reads
the registry only to resolve `session` fields in its records (`REF-1`); it never writes or
validates the registry, and it has no `sessions` command.

## Protocols — the contract

A protocol is a directory under `protocols/` with a manifest, a module and its companion
`stm.md` matrix. `protocol.toml` declares `stm = "stm.md"`; `stm.md` is the matrix, not a synonym
for the protocol. The matrix method and format are owned by the
[state-transition-matrix skill](../../.agents/skills/state-transition-matrix/SKILL.md):
the header carries only the matrix name and initial state; states, events, guards
and invariants are explained around the table. The engine enforces one contract
for every protocol; the rules are grouped by family:

| Family | What it covers |
|---|---|
| DECL | the manifest itself: schema, protocol, prefix, dependencies, declared commands and events |
| ID | the record identity: filename is the ID; IDs are unique across protocols; the record agrees with its protocol |
| PLACE | records live in `entries/`, one file per record |
| SHAPE | frontmatter starts with `protocol`; fields match the manifest; the first content line is an H1; the body matches the declared sections |
| REF | session fields resolve to the workspace session registry; record fields resolve to existing records; dependencies resolve |
| GEN | generated blocks carry their marker and are written only by this tool; views match a fresh fold |
| BEHAVE | every declared command has a handler; subscribed events have publishers and matching payloads |
| LANG | every tracked file is English |

`python tools/tools.py spec state` prints the rules, their IDs and the current protocols. A failed
`python tools/tools.py check` names the rule it enforced by ID. Protocol-specific policy lives beside each
protocol, in `protocols/<protocol>/README.md`.

## Views

`current.md` and `history.md` are generated projections. Each protocol contributes sections through
its manifest and selects its own lines: the engine merges sections, it does not decide what is
latest or what matters. Views carry a generation marker and are never hand-edited.

`current.md` lists active records. `history.md` lists terminal records resolved in the last
`[tools.state].history_days` days; `state read history --all` prints every terminal record. Each
nonempty section is a Markdown table: `| Status | ID | Title | Time |` in `current.md` and
`| Status | ID | Title | Resolved |` in `history.md`, with the ID in backticks, the title plain and
the time at full RFC 3339; the full record owns the details. A section with no rows is omitted and
a view with no rows has no table. Order within a section stays with the protocol: `current`
follows the shared attention-first philosophy and `history` is the resolved-time timeline, as
specified in
[`docs/reference/state-protocol.md`](../../docs/reference/state-protocol.md#view-owned-order).
Sections and Counts are both alphabetical by section title. Counts is one `- Label: value` line per
protocol; the history Counts value is the total terminal count, not the number shown in the window.
Current handoffs are not filtered by age; the `[tools.state].handoff_review_days` clock is a check
owned by the handoff protocol, not a view rule.
The table presentation is ADR 0051, amending ADR 0039's line shape; the exact grammar is
[`docs/reference/view-format.md`](../../docs/reference/view-format.md).

## Commands

Engine commands are fixed: `read [current|history] [--all]`, `fold`, `check`. Protocol
commands are `state <protocol> <verb>`, discovered from the manifest and the module's
`extra_commands()`. `python tools/tools.py spec state` prints every command with its params, mutates flag and
session requirement; help is derived from the same definitions.

Every mutating protocol command, its following fold, `state read`, `state fold` and state checks
run under the host write lock at `tmp/cache/state/state.lock`. This serializes concurrent state
writes, including receipts appended to a shared handoff, and lets reads see a consistent record
and view. Do not clean the `state` cache while a state command is running: `tmp cache clean state`
removes the lock file; a later state command recreates it.

## Checks

`python tools/tools.py check` runs the engine contract above, then each protocol's own `check()`. Exit codes:
0 worked, 1 a check failed, 2 usage or I/O, 3 policy refused.

Some rules need history rather than a file to prove: append-only, no deletion and no renaming.
The tool upholds them and git records them; the check output names what it could not verify in
that run, so a green result never claims more than it proved. Findings go to stdout, followed by
the `HIST` caveat and the final `state check: N problem(s)` summary; the exit code is 1 when there
are problems and 0 otherwise.

## Extending

Add a protocol:

1. create `protocols/<protocol>/` with `protocol.toml`, `stm.md`, a module and its README;
2. register the prefix under `config.toml [ids.prefixes.state]`;
3. run `python tools/tools.py check` and `python tools/tools.py spec state`.

The engine rejects a duplicate protocol, prefix, command path or event; a missing handler; a record
outside `entries/`; and a file whose `protocol` is not registered.
