# State — policy

State is the workspace's record area: what is true now, what was true before, and who saw
it. It holds records, a session ledger, and two generated views. It holds no decisions, no
memory, and no assistants.

## Shape

    .agents/state/
      entries/        one file per record; the frontmatter names its kind
      sessions.md     append-only ledger of sessions
      current.md      generated: unfinished records and pending handoffs
      history.md      generated: terminal records and claimed handoffs
      README.md       this page

| Path | Writer | Lifetime |
|---|---|---|
| `entries/*.md` | `workspace state …` | forever |
| `sessions.md` | `workspace state …` | forever; append-only |
| `current.md` | `workspace state fold` | regenerated |
| `history.md` | `workspace state fold` | regenerated |

## Ledger

`sessions.md` is append-only: one row per session on its first state command. Columns are
`session` and `first_seen`. A session id is the host's authoritative value, used verbatim.
There is no assistant column: persona selection is a lease held by the conversation, not
workspace state.

## Views

`current.md` and `history.md` are generated projections. Kinds contribute sections through
their manifests; each kind decides which of its records appear and in what order. Views carry
a generation marker and are never hand-edited. There is no size cap: a view grows with the work
it describes.

## Rules

- Records are append-only and are never deleted; git is the audit trail.
- An ID is immutable; the filename is the ID.
- Every tracked file is English.
- Never edit a generated block or a generated view.
- Read `current.md` first; open a record only when the work needs it.

The kind contract, commands and checks live in `tools/state/README.md`. Kind policy lives
beside each kind, in `tools/state/kinds/<kind>/README.md`.
