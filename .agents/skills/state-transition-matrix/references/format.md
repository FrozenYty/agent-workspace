# Matrix file format

A matrix file is a complete specification of one stateful region. The matrix is the structural source; the surrounding sections give it meaning.

## Shape

```text
# matrix: <name>
initial: <state>

## States

- `<state>` — meaning.

## Events

- `<event>` — meaning.

## Matrix

| state \ event | <event> | <event> |
|---|---|---|
| <state> (initial) | <cell> | <cell> |
| <state> (terminal) | ✗ | ✗ |

## Guards

- `<state>/<event>` — guard.

## Invariants

- invariant.

## Notes

- optional note.
```

## Required

- `# matrix: <name>` — file identity.
- `initial: <state>` — the initial pseudostate.
- `## States` — one line per state, with its meaning.
- `## Events` — one line per event, with its meaning.
- `## Matrix` — one row per state, one column per event.
- `## Guards` — each guard explained.
- `## Invariants` — global constraints not repeated in cells.

`## Notes` is optional.

## Optional header fields

Only present when used, one per line:

```text
parent: <state>
parallel: <region>, ...
invokes: <matrix>
clear: <state>
```

No `parent: none`, `parallel: none`, `invokes: none`, `driver`, `owner`, `purpose`, or `terminal` header.

The driver is inferred from event columns:

- ordinary event column → event;
- `⏱ <event>` → tick;
- both → mixed.

## Cells

| Cell | Meaning |
|---|---|
| `action → state` | action, then enter state |
| `→ state` | enter state |
| `action —` | internal action |
| `/` | ignored |
| `✗` | impossible |
| `[guard]` | precondition for the rest |
| `! message` | asynchronous message |
| `⏱ event` | tick event |

A cell stays on one line. No blank cells. Every non-terminal state has an exit. Every event column reaches a cell. Terminal states are marked `(terminal)` in their row label.

## Placement in a workspace

```text
tools/<tool>/protocol.toml + stm.md                 # one protocol
tools/<tool>/protocols/<protocol>/protocol.toml + stm.md   # several protocols
```

`tool.toml` declares the tool's protocol posture, not the matrix:

```toml
protocol = "protocol.toml"  # one protocol: root protocol.toml + stm.md
protocol = "protocols"      # several protocols: each has protocol.toml + stm.md
protocol = "none"           # no record protocol, no STM
```

The protocol manifest declares its companion matrix with `stm = "stm.md"`. Every protocol has
exactly one STM; there is no STM without a protocol. Kinds, sources and field contracts are not
protocols and carry no STM. A kind that needs its own states, commands and transitions is promoted
to a protocol.

## Review checklist

- Header has only `initial` and optional composition fields.
- The initial state is a row.
- Every non-terminal state has an exit.
- Every event column has a decision in every row.
- No cell is blank.
- States and Events bullets match the matrix labels.
- Guards and Invariants are explained.
- The owning check accepts the file.
