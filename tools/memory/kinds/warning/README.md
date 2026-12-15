# warning — kind policy

A warning records a silent failure: how to recognize it, why it happens and what to do instead.
It is the right kind when the reusable claim is "this failure mode will trick a competent session".

## Sections

| Section | Writes |
|---|---|
| `When it applies` | Conditions, scope and the situations that do not trigger it. |
| `Symptoms` | Observable signs, expected vs actual, reproduction; this is where observed proof belongs. |
| `Mechanism` | Why it happens, the causal chain, an event timeline or a confirmation probe. |
| `What to do` | Verification, avoidance, repair and checks; put commands and observed results here. |

`Prevents` is a record-level line after the H1. `Former claim` is an optional record-level line after
the sections. There is no separate `Evidence` section: the evidence source checks the three evidence
sections above.

## Template

```markdown
# <claim> — YYYY-MM-DD

**Prevents:** the wrong decision this warning stops.

## When it applies
...

## Symptoms
...

## Mechanism
...

## What to do
...
```

Keep the body prose in English; trigger words and verbatim quotes keep their source language.

When this kind owns the body, set `primary_kind: warning` and list `kinds` in strict kind order;
other kinds in `kinds` are tags only.
