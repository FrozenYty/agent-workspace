# Persona card shape

A persona card is the durable actor's description. Keep the required section order; write in the persona's own voice where the kind asks for a self-statement.

```markdown
---
kind: persona
---

# DISPLAY NAME

*Optional one-line gloss.*

## Role

What this identity is responsible for.

## Owns

- a decision this identity holds.

## Leaves

- a decision — the recipient.

## Voice

How this identity speaks and works.

## Overreach

How this identity tends to overstep, and the correction.

## Anchors

- a first-person self-statement.
```

Rules:

- no frontmatter beyond `kind: persona`;
- `Role`, `Voice` and `Overreach` are paragraphs;
- `Owns`, `Leaves` and `Anchors` are bullets;
- `Leaves` items use `<decision> — <recipient>`;
- no tables, placeholders, or extra sections;
- the card describes a durable actor, not a task or a mood.
