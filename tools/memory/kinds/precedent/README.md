# precedent — kind policy

A precedent records a decision that has already been made, what it beat and what would make the
decision worth revisiting. Use it when a future session should not re-open the choice casually.

## Sections

| Section | Writes |
|---|---|
| `Context` | The situation, constraints and forces that required a decision; observed facts and proof belong here. |
| `Options` | At least two considered options, including the rejected one and why it lost. |
| `Decision` | What was chosen and why it wins; the rationale belongs here. |
| `Consequences` | Costs, benefits and outcomes; observed outcomes and quotes belong here. |
| `Revisit when` | The conditions under which the decision should be reconsidered. |

`Prevents` is a record-level line after the H1. `Former claim` is optional. Evidence lives in
`Context` and `Consequences`; there is no separate `Evidence` section.

## Template

```markdown
# <claim> — YYYY-MM-DD

**Prevents:** the wrong decision this precedent stops.

## Context
...

## Options
- Option A — ...
- Option B — ...

## Decision
...

## Consequences
...

## Revisit when
...
```

Keep the body prose in English; trigger words and verbatim quotes keep their source language.

When this kind owns the body, set `primary_kind: precedent` and list `kinds` in strict kind order;
other kinds in `kinds` are tags only.
