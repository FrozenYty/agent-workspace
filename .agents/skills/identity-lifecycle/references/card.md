# Persona card shape

A persona card is a durable role charter: what the role is for, what it decides, what it leaves,
how it speaks, how it overreaches and what anchors it. Keep the required section order; write in
the role's own voice where the kind asks for a self-statement.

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
- no holder, state, tenure history, links or generated blocks; those belong to tenure events and
  read-side routing;
- `Role`, `Voice` and `Overreach` are paragraphs;
- `Owns`, `Leaves` and `Anchors` are bullets;
- `Leaves` items use `<decision> — <recipient>`;
- no tables, Markdown links, generated lines, extra headings, fill placeholders, or extra
  sections;
- the card describes a durable role, not a session, a task or a mood; it is not a handoff, a
  memory entry or a copy of the workspace rules.
