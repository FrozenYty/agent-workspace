# matrix: succession
driver: event
initial: offered

| state \ event | accept | withdraw |
|---|---|---|
| offered (initial) | [session ≠ written_by, synthesis] accept() → accepted | [session = written_by, reason] withdraw() → withdrawn |
| accepted (terminal) | ✗ | ✗ |
| withdrawn (terminal) | ✗ | ✗ |

notes:
- a succession is offered by the outgoing holder.
- accept requires a synthesis from the incoming holder.
- withdraw requires the writer and a reason.
