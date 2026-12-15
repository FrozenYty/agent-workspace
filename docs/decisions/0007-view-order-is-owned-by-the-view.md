# 0007 — View order is owned by the view

- **Status:** Superseded
- **Date:** 2026-12-09
- **Supersedes:** —
- **Superseded by:** 0029

## Context

Time-sortable IDs invite a global rule such as "always sort ascending". That rule would be
wrong: state's current view orders by claim and waiting, its history view reads
chronologically, memory ranks by citations, and scratch is a recency-first working area. A
global sort setting would also make generated views depend on configuration, so the same
tree would produce different files.

## Decision

The view owns its order; an ID's lexical time order is an identity property, not a sorting
policy.

- `state/current.md`: claimed, then waiting, then open.
- `state/history.md`: chronological.
- `tmp/index.md`: kind order, then newest first within an indexed kind.
- `tmp list` cache section: tool name ascending.
- Memory index: citation count, then verification date, then name.
- No global sort configuration. A generated artifact has exactly one deterministic order;
  check compares against it.

## Rationale

- A generated file must be reproducible; a configurable order would make check depend on
  configuration rather than on the tree.
- Different views answer different questions; one order cannot serve all of them.
- The ID remains a stable, sortable identity without becoming a UI policy.

## Consequences

- Each view documents its order beside the command or in its area README.
- A presentation flag may reverse output for a reader, but it never changes the generated
  artifact.
- Future views must choose and document their order rather than inherit a default.

## Revisit when

- A view genuinely has two audiences with incompatible orders and a fixed order cannot serve
  both.
