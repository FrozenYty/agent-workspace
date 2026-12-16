# State — policy

State is the workspace's record area: what is true now and what was true before. It holds
records and two generated views. It holds no decisions, no memory and no assistants.

The workspace-wide session ledger lives outside this area at `.agents/sessions.md`. It is shared
lib state: the kernel writes it, and state reads it when validating `session` fields. It is not
owned by the state area.

## Shape

```text
.agents/state/
  entries/        one file per record; the frontmatter names its protocol
  current.md      generated: unfinished records and pending handoffs
  history.md      generated: terminal records and claimed handoffs
  README.md       this page
```

| Path | Writer | Lifetime |
|---|---|---|
| `entries/*.md` | `python tools/tools.py state <protocol> …` | forever |
| `current.md` | `python tools/tools.py state fold` | regenerated |
| `history.md` | `python tools/tools.py state fold` | regenerated |

## Ledger

`.agents/sessions.md` is workspace-wide and append-only: one row per session on its first
`requires_session` command. Columns are `session` and `first_seen`. A session id is the host's
authoritative value, used verbatim. There is no assistant column: persona selection is a lease
held by the conversation, not workspace state.

State reads the ledger; it does not write it.

## Views

`current.md` and `history.md` are generated projections. Protocols contribute sections through
their manifests; each protocol decides which of its records appear and in what order. Views carry
a generation marker and are never hand-edited.

## Rules

- Records are append-only and are never deleted; git is the audit trail.
- An ID is immutable; the filename is the ID.
- Every tracked file is English.
- Never edit a generated block or a generated view.
- Read `current.md` first; open a record only when the work needs it.

The protocol contract, commands and checks live in `tools/state/README.md`. Protocol policy lives
beside each protocol, in `tools/state/protocols/<protocol>/README.md`.
