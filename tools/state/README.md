# state — tool, the workspace's record area

State owns what is true now and what was true before: records and the two generated views. The
workspace-wide session ledger is shared lib state that state reads and validates; it is not a
state area. State owns no decisions, no memory, and no assistants. Records are append-only and
are never deleted; git is the audit trail; every tracked file is English.

## Shape

    tools/state/
      tool.toml           protocol = "protocols"; the tool's static commands
      state.py            HANDLERS, extra_commands(), check()
      protocols/<protocol>/       one directory per record protocol
        protocol.toml         manifest: fields, sections, commands, events
        stm.md                the complete state-transition matrix
        <protocol>.py         load / view / problems / handlers
        README.md         the protocol's own policy

The engine is fixed. Protocols are discovered; the engine never names one. State is the first
protocol surface; the general protocol/STM pairing rules are in
[`docs/reference/protocol.md`](../../docs/reference/protocol.md).

## Ledger

`.agents/sessions.md` is the workspace-wide session ledger: a shared lib registry,
not a state area. It is the roll of sessions that have performed a
`requires_session` command. The kernel appends one row on the first such command,
under the host lock at `tmp/cache/lib/sessions.lock`.
Rows stay in `first_seen` order; existing rows are never sorted or rewritten, and
registering an existing session is a no-op. A session that only reads, designs or
writes tmp is not on the roll. Columns are `session` and `first_seen`; a session
id is the host's authoritative value, used verbatim. There is no assistant
column. State reads the ledger and validates it; it does not write it.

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
| REF | session fields resolve to the ledger; record fields resolve to existing records; dependencies resolve |
| LEDGER | the session ledger: row shape, unique sessions, RFC 3339 `first_seen` and nondecreasing order |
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
item is `- [status] ID — title · detail`; Counts is one `label value` line per protocol. The
history Counts value is the total terminal count, not the number shown in the window.

## Commands

Engine commands are fixed: `read [current|history] [--all]`, `fold`, `check`, `sessions`. Protocol
commands are `state <protocol> <verb>`, discovered from the manifest and the module's
`extra_commands()`. `python tools/tools.py spec state` prints every command with its params, mutates flag and
session requirement; help is derived from the same definitions.

## Checks

`python tools/tools.py check` runs the engine contract above, then each protocol's own `check()`. Exit codes:
0 worked, 1 a check failed, 2 usage or I/O, 3 policy refused.

Some rules need history rather than a file to prove: append-only, no deletion and no renaming.
The tool upholds them and git records them; the check output names what it could not verify in
that run, so a green result never claims more than it proved.

## Extending

Add a protocol:

1. create `protocols/<protocol>/` with `protocol.toml`, `stm.md`, a module and its README;
2. register the prefix under `config.toml [ids.prefixes.state]`;
3. run `python tools/tools.py check` and `python tools/tools.py spec state`.

The engine rejects a duplicate protocol, prefix, command path or event; a missing handler; a record
outside `entries/`; and a file whose `protocol` is not registered.
