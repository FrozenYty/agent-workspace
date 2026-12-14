# 0020 — How-to headings are verb-led and unnumbered

- **Status:** Accepted
- **Date:** 2026-12-14
- **Supersedes:** —
- **Superseded by:** —

## Context

`docs/how-to/specialize.md` mixed numbered step headings (`## 1. Choose the workspace facts`) with
unnumbered ones (`## Before you start`, `## Done when`, `## Rollback`), and it carried two goals:
creating a specialization and syncing a generic change back to the template. No rule owned how-to
heading style, and no check could report the drift.

## Decision

A how-to page answers one goal. Its H1 and H2 headings are verb-led and unnumbered; `Before you
start` and `Done when` are the reserved prerequisite and completion slots; a sequence inside one
step is a numbered list. The sync-back procedure is its own page,
`docs/how-to/sync-with-template.md`. `check` reports `SHAPE-5` when a how-to H2 starts with a
number.

## Rationale

- Numbering is a property of an ordered list, not of a section heading; mixing both on one page
  makes the outline ambiguous and renumbering is a recurring edit.
- One goal per page is the how-to type's own rule: two goals in one page serve neither.
- Verb-led, parallel headings follow the style guidance used by large documentation sets and
  survive reordering without renumbering.
- The drift already happened, so the check is earned: it can fail on a real page.

## Consequences

- `docs/how-to/specialize.md` loses its step numbers and its sync section; the return path moves to
  `docs/how-to/sync-with-template.md` with its own router row.
- `check` gains `SHAPE-5` for how-to pages; a numbered step heading is reported instead of silently
  becoming the local style.
- Existing how-to pages pass; `explanation/philosophy.md` keeps its numbered headings because those
  enumerate principles rather than steps.

## Revisit when

- a how-to genuinely needs numbered headings because it has many long steps with their own
  sections;
- the check reports a false positive on a legitimate how-to shape.
