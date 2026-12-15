# 0025 — Memory entry bodies are list items

- **Status:** Superseded
- **Date:** 2026-12-15
- **Supersedes:** —
- **Superseded by:** 0027

## Context

A memory entry's four questions were written as four adjacent bold lines. The parser reads them by
line prefix, so the shape passed every check, but CommonMark joins adjacent lines into one
paragraph: a human opening the file in a Markdown preview saw `Prevents`, `When`, `Why` and `Do`
run together, and the Evidence line as another dense block. Memory is read in the editor as well
as by commands, and the first-read impression matters; the format should show the four questions
without changing the machine contract, the frontmatter fields or the one-file record.

## Decision

- The four body labels are list items, one line each: `- **Prevents:**`, `- **When:**`,
  `- **Why:**`, `- **Do:**`.
- `Former claim` is an optional list item (`- **Former claim:**`) after `Do`.
- `Evidence` is the last single line with a bold label: `**Evidence:** ...`, separated from the
  list by a blank line.
- The parser accepts both this list shape and the earlier plain shape (plain `**Prevents:**` lines
  and `Evidence: ...`), so existing entries need no rewrite; new entries use the list shape.
- The frontmatter stays as it is; the H1, the four questions, the evidence rule and the field set
  are unchanged.

## Rationale

- A list makes the four boundaries visible in every Markdown renderer and gives wrapped lines a
  hanging indent; the bold Evidence label separates the proof from the questions.
- Keeping the parser compatible avoids a migration and keeps old entries valid; the shape is a
  presentation decision, not a new field or a second record.
- The frontmatter table is machine metadata; hiding or duplicating it would add a second truth for
  a cosmetic gain, so it stays.
- The reference, the fixture and the new entries all show the list shape, so a reader who copies
  the reference gets the readable rendering.

## Consequences

- New memory entries render as four list items plus a bold evidence line; the frontmatter still
  renders as a metadata table in viewers that display it.
- `memory check` continues to accept the old shape; tests cover the legacy plain shape and use the
  list shape in the shared fixture.
- The authoring reference and the tool README describe both shapes; no schema or command changes.
- Existing entries may be reformatted to the list shape without changing their text or evidence.

## Revisit when

- a viewer hides the frontmatter or the list shape becomes a burden;
- entries need a structure richer than four one-line questions;
- a consumer requires plain labels only.
