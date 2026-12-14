# 0004 — Invariant families and rule IDs

- **Status:** Accepted
- **Date:** 2026-12-09
- **Supersedes:** —
- **Superseded by:** —

## Context

Check messages need a stable anchor. A prose list of rules drifts as rules are added, removed or
split, and a number with no identity cannot be cited.

## Decision

Invariants are grouped into eight families: declaration (DECL), identity (ID), placement
(PLACE), structure (SHAPE), references (REF), generated output (GEN), behavior (BEHAVE) and
language (LANG).

Every rule has an ID of the form `FAMILY-n`. IDs are append-only: a removed rule keeps its ID and
is marked retired; numbers are never reused or renumbered. `python tools/tools.py spec state` prints the rules
and their IDs; `python tools/tools.py check` cites the ID it enforced.

Rules that a single file cannot prove — append-only, no deletion, no renaming — form the history
family (HIST) and are reported by `python tools/tools.py check` as unverified in that run, with git as the
evidence. A README lists families, never counts or full enumerations.

## Rationale

- A cited rule survives rewording; a count does not.
- Families are stable categories; rules and their numbers can change inside them.
- Reporting what was not verified is the difference between evidence and assurance.

## Consequences

- Check output is stable enough to cite in reviews and decisions.
- Adding a rule updates the spec and check, not every README.
- A green check never claims more than it verified.

## Revisit when

- A family stops being orthogonal, a rule changes family, or the engine learns to prove a
  history rule from repository data.
