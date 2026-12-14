# 0005 — Docs directory conventions

- **Status:** Superseded
- **Date:** 2026-12-09
- **Supersedes:** —
- **Superseded by:** 0018

## Context

Documentation accumulated without a rule for where a page belongs. Two failures were measured in
the previous systems: pages organised by the moment they were written rather than the question
they answer, and hand-maintained indexes that drifted as documents were added. Diátaxis and the
two app repositories agree that a page's type should decide its home; both apps also keep the
router and the roadmap at the root of `docs/`.

## Decision

`docs/` holds two orientation pages at its root and four type directories:

- `README.md` routes by question; `roadmap.md` describes what is not done.
- `explanation/` answers why the current design is reasonable.
- `reference/` answers what exists and which facts a specialization must fill.
- `how-to/` answers how to complete a procedure.
- `decisions/` holds architecture decision records, four-digit numbering, one decision per file.

The type is the directory; a page does not repeat its type in the H1. A new page is a file in an
existing type directory. A genuinely new type gets a new directory; that is additive, and
existing pages never move. There is no tutorial directory: the readers are agents and one owner,
not a class of learners. Templates, policies and records live with the mechanism they serve, not
under `docs/`.

No hand-maintained index of the documentation corpus exists. The directory listing and the ADR
numbering are the list; if a list is ever needed, a tool generates it.

## Rationale

- The reader's question is stable; the current volume of documentation is not.
- A page that moves breaks links; a page that is added does not.
- An orientation page is singular, so `roadmap.md` belongs at the root rather than in a
  `plan/` directory that would nest one page inside a type.
- Records and policies already have homes beside their mechanisms; copying them into `docs/`
  would create a second truth.

## Consequences

- `python tools/tools.py check` verifies the layout, the H1 of every page, and ADR numbering and
  supersession links; it does not verify membership in an index.
- A new document costs one file and, at most, one router line.
- The roadmap is hand-written intent and must be kept honest by review; it never lists the live
  task queue.

## Revisit when

- A second audience appears that needs guided learning, or a corpus index is requested by a
  reader without access to the repository.
