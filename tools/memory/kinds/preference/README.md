# preference — kind policy

A preference records how the owner wants the work done when no contract or handbook page owns the
choice. Put the force in the rule wording: `Never`, `Always`, `Prefer` or `Default to`.

## Sections

| Section | Writes |
|---|---|
| `Rule` | The directive, with its force in the wording. |
| `Scope` | What it applies to and where it stops. |
| `Why` | The owner's rationale, and the owner's words or session that prove it. |
| `Exceptions` | Explicit exceptions; write `None` when there are none. |

`Prevents` is a record-level line after the H1. `Former claim` is optional. Evidence lives in
`Why`; there is no separate `Evidence` section.

## Template

```markdown
# <claim> — YYYY-MM-DD

**Prevents:** the wrong action this preference stops.

## Rule
...

## Scope
...

## Why
...

## Exceptions
...
```

Keep the body prose in English; trigger words and verbatim quotes keep their source language.

When this kind owns the body, set `primary_kind: preference` and list `kinds` in strict kind order;
other kinds in `kinds` are tags only.
