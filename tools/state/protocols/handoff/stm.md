# matrix: handoff
driver: event
initial: pending

| state \ event | claim | dismiss |
|---|---|---|
| pending (initial) | [session ≠ written_by] claim() → claimed | [session = written_by, reason] dismiss() → dismissed |
| claimed (terminal) | ✗ | ✗ |
| dismissed (terminal) | ✗ | ✗ |

notes:
- a pending handoff is claimed by its successor or dismissed by its writer.
- claimed and dismissed are terminal; a new handoff is a new record.
