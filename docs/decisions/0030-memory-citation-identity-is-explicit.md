# 0030 — Memory citation identity is explicit

- **Status:** Accepted
- **Date:** 2026-12-15
- **Supersedes:** —
- **Superseded by:** —

## Context

`uses.md` stores one append-only row per citation. The original design deliberately did not
deduplicate by entry: one memory can be used repeatedly, and every use is a real event. That left
two questions open: how to stop an accidental retry from inflating the citation count, and whether
a mistaken citation can be retracted. The owner decided: repeated use must remain possible; a
citation is identified by `(entry, session, decision)`; duplicate submissions are refused;
decisions compare after whitespace and case normalization; no retraction is added.

## Decision

- **A citation's identity** is `(entry, session, decision)`. The `decision` comparison collapses
  whitespace and casefolds; the stored decision collapses whitespace while preserving its case.
  `evidence` is not part of the key. One decision may cite several entries because `entry` is in
  the key.
- **Repeated use is allowed** when the decision differs or the session differs. The same entry
  may therefore have many citations, and each accepted citation counts once.
- **A duplicate is refused.** `memory use` checks the key before appending; an existing row
  produces a refusal that names the entry, session and existing date. No row is appended, no
  recall line is ticked, and no view is regenerated. There is one citation per decision for an
  entry in a session.
- **Derived counts use distinct keys.** Citation count, last citation date and never-cited count
  ignore repeated rows with the same natural key. `memory check` reports duplicate rows as
  `BEHAVE-3` (with the first line) and does not auto-delete them; the write guard prevents new
  duplicates.
- **No retraction.** A citation is a historical fact: it records that the entry was used to
  change a decision at that time. Retirement, revival, a later reversal of the decision or a
  re-wording do not remove it. There is no `memory unuse` command and no retraction row format.
  Editing or deleting a `uses.md` row is outside the append-only contract and `HIST`; a future
  retraction design needs its own ledger/format decision.
- **Values are single-line table cells.** `--evidence` must be single-line; blank values, literal
  pipes and structurally invalid entries remain refused. A duplicate refusal is a normal command
  outcome, not a check failure.

## Rationale

- Deduplicating by entry would erase legitimate repeated use; deduplicating by decision keeps the
  reuse that matters and suppresses only the same event recorded twice.
- The natural key already exists in the ledger; no new citation id, column, command or migration
  is needed. Whitespace/case normalization catches trivial re-typing without changing the stored
  wording.
- Session scoping keeps provenance: the same entry changing the same stated decision in a later
  session is a new use. A global `(entry, decision)` key would silently merge those events.
- Refusing duplicates keeps the ledger clean and makes the citation count equal to accepted use
  events. Counting distinct keys is a defensive read rule for legacy or hand-edited rows.
- No retraction keeps the append-only audit honest. Removing a citation later is a different
  problem from recording one twice; it needs an explicit ledger/action design when the need is
  proven.

## Consequences

- Retrying `memory use` with the same decision is refused; a repeated use needs a different
  decision phrase or a different session. Rephrasing the same decision in a way normalization does
  not catch remains undetectable; the decision is expected to name the decision, not be a random
  label.
- `memory check` reports legacy duplicate keys as `BEHAVE-3`; `uses.md` stays append-only and gains
  no retraction state. The local `uses.md` is empty, so no row migration is needed.
- ADR 0029's use ranking and recall policy remain in force; ADR 0011's citation principle remains:
  a use is an explicit citation and the only ranking signal. The STM's `use` guard and invariant
  note the natural-key refusal and that no event retracts a citation.

## Revisit when

- a citation must be withdrawable (wrong entry, invalid proof, reversed decision), or
- decision phrasing is too unstable for a natural-key guard, or
- a cross-session decision identity or machine-verifiable use id becomes necessary.
