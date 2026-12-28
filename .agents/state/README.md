# State — policy

State is the workspace's record area: what is true now and what was true before. It holds
records and two generated views. It holds no decisions, no memory and no assistants.

The workspace-wide session registry lives outside this area at `.agents/sessions.md`. It is a
check-owned cross-area contract: the kernel writes it, check validates it, and state reads it only
when validating `session` fields. It is not owned by the state area.

## Shape

```text
.agents/state/
  entries/        one file per record; the frontmatter names its protocol
  current.md      generated: unfinished tasks and pending or acknowledged handoffs
  history.md      generated: terminal tasks and retired handoffs
  README.md       this page
```

| Path | Writer | Lifetime |
|---|---|---|
| `entries/*.md` | `python tools/tools.py state <protocol> …` | forever |
| `current.md` | `python tools/tools.py state fold` | regenerated |
| `history.md` | `python tools/tools.py state fold` | regenerated |

## Session registry

`.agents/sessions.md` is the workspace-wide session registry, outside this area. The check tool
owns its contract. It is append-only: one row per session on its first `requires_session` command,
columns `session` and `first_seen`. A session id is the host's authoritative value, used verbatim.
There is no assistant column: role selection is held by the conversation and recorded by identity
tenure events, not workspace state. The kernel writes the registry; check validates it; state reads
it only for `session` references.

## Views

`current.md` and `history.md` are generated projections. Protocols contribute sections through
their manifests; each protocol decides which of its records appear and in what order. Views carry
a generation marker and are never hand-edited.

Every item appears once in its protocol's table under the exact columns in
[`docs/reference/view-format.md`](../../docs/reference/view-format.md). The record owns the
details. `current` orders by the shared attention-first philosophy and `history` by
`resolved_at` forward; see [`docs/reference/state-protocol.md`](../../docs/reference/state-protocol.md#view-owned-order).

## Rules

- Records are append-only and are never deleted; git is the audit trail.
- An ID is immutable; the filename is the ID.
- Every tracked file is English.
- Never edit a generated block or a generated view.
- Read `current.md` first; open a record only when the work needs it.

The protocol contract, commands and checks live in `tools/state/README.md`. Protocol policy lives
beside each protocol, in `tools/state/protocols/<protocol>/README.md`.
