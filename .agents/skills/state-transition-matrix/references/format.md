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
tools/<tool>/stm.md
tools/<tool>/kinds/<kind>/stm.md
tools/state/protocols/<protocol>/stm.md
```

A tool declares its matrix in `tool.toml`:

```toml
stm = "stm.md"       # one tool-level matrix
stm = "protocols"    # each protocol has stm.md
stm = "none"         # no persistent state
```

A kind or protocol that has its own state may declare `stm = "stm.md"`.

## Review checklist

- Header has only `initial` and optional composition fields.
- The initial state is a row.
- Every non-terminal state has an exit.
- Every event column has a decision in every row.
- No cell is blank.
- States and Events bullets match the matrix labels.
- Guards and Invariants are explained.
- The owning check accepts the file.
