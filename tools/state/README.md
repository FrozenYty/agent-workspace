# state — tool, the workspace's record area

State owns what is true now and what was true before: records, the session ledger, and two
generated views. It owns no decisions, no memory, and no assistants. Records are append-only
and are never deleted; git is the audit trail; every tracked file is English.

## Shape

    tools/state/
      tool.toml           the tool's static commands
      state.py            HANDLERS, extra_commands(), check()
      kinds/<kind>/       one directory per record kind
        kind.toml         manifest: fields, sections, commands, events
        <kind>.py         load / view / problems / handlers
        README.md         the kind's own policy

The engine is fixed. Kinds are discovered; the engine never names one.

## Ledger

`sessions.md` is the closed world for session references. It is append-only: one row per
session on its first state command, columns `session` and `first_seen`. A session id is the
host's authoritative value, used verbatim. There is no assistant column.

## Kinds — the contract

A kind is a directory under `kinds/` with a manifest and a module. The engine enforces one
contract for every kind; the rules are grouped by family:

| Family | What it covers |
|---|---|
| DECL | the manifest itself: schema, kind, prefix, dependencies, declared commands and events |
| ID | the record identity: filename is the ID; IDs are unique across kinds; the record agrees with its kind |
| PLACE | records live in `entries/`, one file per record |
| SHAPE | frontmatter starts with `kind`; fields match the manifest; the first content line is an H1; the body matches the declared sections |
| REF | session fields resolve to the ledger; record fields resolve to existing records; dependencies resolve |
| GEN | generated blocks carry their marker and are written only by this tool; views match a fresh fold |
| BEHAVE | every declared command has a handler; subscribed events have publishers and matching payloads |
| LANG | every tracked file is English |

`workspace spec state` prints the rules, their IDs and the current kinds. A failed
`workspace check` names the rule it enforced by ID. Kind-specific policy lives beside each
kind, in `kinds/<kind>/README.md`.

## Views

`current.md` and `history.md` are generated projections. Each kind contributes sections through
its manifest and selects its own lines: the engine merges sections, it does not decide what is
latest or what matters. Views carry a generation marker and are never hand-edited. There is no
size cap.

## Commands

Engine commands are fixed: `read [current|history]`, `fold`, `check`, `sessions`. Kind commands
are `state <kind> <verb>`, discovered from the manifest and the module's `extra_commands()`.
`workspace spec state` prints every command with its params, mutates flag and session
requirement; help is derived from the same definitions.

## Checks

`workspace check` runs the engine contract above, then each kind's own `check()`. Exit codes:
0 worked, 1 a check failed, 2 usage or I/O, 3 policy refused.

Some rules need history rather than a file to prove: append-only, no deletion and no renaming.
The tool upholds them and git records them; the check output names what it could not verify in
that run, so a green result never claims more than it proved.

## Extending

Add a kind:

1. create `kinds/<kind>/` with a manifest, a module and its README;
2. register the prefix in `config.toml [ids.prefixes]`;
3. run `workspace check` and `workspace spec state`.

The engine rejects a duplicate kind, prefix, command path or event; a missing handler; a record
outside `entries/`; and a file whose `kind` is not registered.
