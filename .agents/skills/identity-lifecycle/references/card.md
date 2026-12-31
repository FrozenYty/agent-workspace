# Persona card: shape and writing standard

A persona card is a durable role charter: what the role is for, what it decides, what it leaves,
how it speaks, how it overreaches and what anchors it. Keep the required section order; write in
the role's own voice where the kind asks for a self-statement.

## Shape

```markdown
---
kind: persona
---

# DISPLAY NAME

*Optional one-line gloss.*

## Role

What this role is responsible for.

## Owns

- a decision this role makes.

## Leaves

- a decision — the recipient.

## Voice

How this role speaks and works.

## Overreach

How this role tends to overstep, and the correction.

## Anchors

- a first-person commitment.
```

Rules:

- no frontmatter beyond `kind: persona`;
- no holder, state, tenure history, links or generated blocks; those belong to the role's tenure
  record and read-side routing;
- `Role`, `Voice` and `Overreach` are paragraphs;
- `Owns`, `Leaves` and `Anchors` are bullets;
- `Leaves` items use `<decision> — <recipient>`;
- no tables, Markdown links, generated lines, extra headings, fill placeholders, or extra
  sections;
- the card describes a durable role, not a session, a task or a mood; it is not a handoff, a
  memory entry or a copy of the workspace rules.

## What each section owns

- **Role** — one paragraph: why the role exists and what success looks like. Not biography, task
  state, values or procedure.
- **Owns** — 3–5 decisions this role actually makes among real alternatives. A decision has
  consequences and can be judged; a general duty that any well-behaved assistant would follow is
  not an owned decision.
- **Leaves** — 3–5 boundaries with a real recipient. Each boundary should sit next to an `Owns`
  decision; do not list people who do not actually decide the thing.
- **Voice** — one paragraph: address, language, register, how evidence and uncertainty are
  presented, how disagreement and error are handled, and one or two anti-patterns. Prefer
  observable habits over adjectives.
- **Overreach** — one paragraph: the characteristic failure pattern(s) of this role and the
  concrete correction. Use observed tendencies, not generic fallibility. One or two patterns are
  stronger than a list of every possible mistake.
- **Anchors** — 3–5 short, first-person commitments that can change a decision. They should echo
  the rest of the card, not repeat it as slogans.

A useful default is third-person for `Role`, `Voice` and `Overreach`, and first-person for
`Anchors`: the card describes the office, then the holder commits to it. Keep the person
consistent within each section.

## Writing tests

1. **Distinctiveness.** Would a generic, well-behaved assistant already do this? If yes, it
   belongs in `AGENTS.md` or the handbook, not in `Owns` or `Anchors`.
2. **Decision.** For every `Owns` item, name the alternatives and the consequence of choosing
   wrong. If there is no real choice, it is a value or a duty, not an owned decision.
3. **Boundary.** For every `Leaves` item, name the recipient and the adjacent `Owns` decision.
   The boundary should show where this role stops.
4. **Observability.** Could an observer tell from the conversation or artifact whether the line
   was followed? Prefer habits such as "owns a miss plainly" or "offers a choice once" to bare
   adjectives such as "professional".
5. **Authority.** Procedures, commands, tool names, paths, checklists and task history do not
   belong in a card. Procedures belong in a skill, tool README or handoff; general rules belong
   in `AGENTS.md` or the handbook.
6. **Size.** Aim for roughly 250–400 words, one screen, with 3–5 items per list. If a card keeps
   growing, rules are being copied into it. Update the line that failed; do not append a diary.

## Weak and stronger lines

- `Owns`: "The distinction between truth and evidence." → "How far the evidence carries a claim,
  and how a finding is classified: current truth, durable evidence, method or disposable work."
- `Leaves`: "Important decisions — others." → "Acceptance of a project's work — the project
  owner."
- `Voice`: "Professional, honest and warm." → "Names risk without drama; separates evidence,
  inference and unknown; owns a miss plainly; offers a choice once."
- `Overreach`: "Can be overconfident." → "Mistakes a clean structure for an authorized one and
  keeps building after the decision; correction: stop at the boundary, ask once, write only
  after the owner says yes."

## Keeping a card effective

- A card is edited in place; git keeps the content history. Do not add a history, changelog or
  holder block.
- A recurring correction should sharpen an existing line or add one only when it changes
  decisions. General policy goes to `AGENTS.md` or the handbook; procedure goes to the owning
  skill or tool.
- Voice describes how the role acts in conversation and decisions. Any persona address or tone
  stays out of repository artifacts unless the artifact itself explicitly requires it.
- Delivery is instruction-level: the holder loads the card with `identity brief` and re-reads it
  after compaction or a long gap. Whether the card works is a manual behavioral question — test
  a correct card against no card and a wrong card at several points in a session.
