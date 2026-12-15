# concept — kind policy

A concept explains how something works well enough to predict its failures. Use it when the
reusable claim is a mechanism or model, not an instruction and not a decision.

## Sections

| Section | Writes |
|---|---|
| `Mechanism` | How it works; the essential characteristics and causal relationships. |
| `Examples` | Positive examples and non-examples; observed cases that show the concept and its edge. |
| `Failure modes` | What the mechanism predicts when it goes wrong; places where the model breaks. |
| `Limits` | Where the model stops applying and what it does not explain. |

`Prevents` is a record-level line after the H1. `Former claim` is optional. Evidence lives in
`Examples` and `Failure modes`; there is no separate `Evidence` section.

## Template

```markdown
# <claim> — YYYY-MM-DD

**Prevents:** the wrong model or decision this concept stops.

## Mechanism
...

## Examples
...

## Failure modes
...

## Limits
...
```

Keep the body prose in English; trigger words and verbatim quotes keep their source language.

When this kind owns the body, set `primary_kind: concept` and list `kinds` in strict kind order;
other kinds in `kinds` are tags only.
