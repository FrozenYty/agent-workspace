# 0029 — Memory ranks by use and records session recalls

- **Status:** Accepted
- **Date:** 2026-12-15
- **Supersedes:** 0007, 0011
- **Superseded by:** —

> Amended by [ADR 0047](0047-adopt-a-tool-output-contract.md): a `memory search` miss now prints
> `memory search: no matches` on stdout and exits 0 without recording a recall; it is a
> successful empty result, not a failed probe. The rank order, recall recording and all other
> clauses remain.
>
> Amended by [ADR 0050](0050-two-phase-lifecycle.md): when memory is enabled, the generated
> startup and finish views carry read-only `memory list` (25) and `memory check` (20) steps, and
> AGENTS carries out every generated finish step and reads its owner README. Memory remains
> optional at enablement and no other skill requires its method; "no leakage" below is read with
> this conditional phase participation. Rank, recall, citation and STM clauses remain.
>
> Presentation of `index.md` and `retired.md` amended by
> [ADR 0051](0051-generated-record-views-are-tables.md): they are tables (`| Entry | Kinds |` and
> `| Entry | Kinds | Retired on |`) with the entry name in code. Rank order, the kind legend,
> the `memory search` line format, pending-recall notes and the session recall checklist
> described below are unchanged.

## Context

The memory views ranked entries differently: `index.md` used citation count, then `verified_on`,
then name; `retired.md` used `retired_on` and name; search sorted by name. ADR 0011 declared that
there is no consult/read log and that only `memory use` records a citation. The owner wanted one
rank rule across views, and wanted to stop shipping a real but unfixed problem: a session reads a
recalled entry, uses it, and forgets to run `memory use`; or reads it and decides not to use it,
then keeps re-analysing it. Search results had also drifted from the owner's intent: the search
line is a locator, never evidence, and must not encourage snippet reading by showing lines, limits
or totals.

## Decision

- **View-owned order remains.** Each generated view documents its own order, and there is no
  global sort configuration. This decision changes the memory views' order, not the state or tmp
  orders.
- **One rank order** is shared by `index.md`, `retired.md`, `memory search` and pending recall
  notes: citation count descending, then status (`verified`, `candidate`, `retired`), then last
  citation date descending, then name ascending. `verified_on` becomes a review clock only.
  `retired.md` first sorts by `retired_on` descending, then rank order.
- **`index.md`** stays a flat active list with the kind legend and `[kinds]` in strict kind order;
  it does not display citation counts. **`memory search`** shows
  `name [kinds][ [retired]] [cited N] — <line>` with `[cited N]` always present. The line prefers
  a body line containing every query word, then the first body line containing any query word,
  then the H1 title. A miss prints one failed-probe message and exits 1; line numbers, `--limit`
  and match totals are not restored. Search remains read-only with respect to entries, uses and
  ranking.
- **Search records recall.** `memory search` requires a session (`requires_session = true`,
  `mutates = true`) and appends each hit to the current session's checklist at
  `.agents/memory/recalls/<session>.md`. The filename is the session id itself; no second recall id
  is allocated. One row per session-entry records the first recall date and entry name only; query,
  source, rank and citation count are not stored. `memory search` never writes `uses.md`.
- **The checklist is a review surface, not a use ledger.** Each row is a Markdown task item:
  `- [ ] YYYY-MM-DD — entry` is unreviewed, `- [x] ...` is reviewed. `memory use` ticks the matching
  line (and ticks a new line immediately when the session already cited the entry); after reading a
  full entry that did not change a decision, the agent ticks its line. Ticked rows are never
  pending again. Rows are not deleted; ticks are edited in place, so this file is session working
  state, not an append-only audit ledger. `uses.md` stays the global append-only citation record.
- **No new command.** `memory check` prints a note for the current session's unticked, verified,
  uncited recalled entries, in rank order with names and kinds; ticked entries and entries cited by
  the session are excluded. The note does not fail the check, and `check(ctx)` stays problems-only.
  The aggregate `tools.py check` validates recall files as area problems but never prints pending
  notes. The method lives only in the memory-owned `memory-lifecycle` skill; its owner `## Finish`
  section points there, and the generated finish view carries the read-only `memory check` entry
  point. The skill tells the agent to run `memory check` before stopping, open each listed entry
  and either cite or tick it.
- **No leakage into other skills; conditional phase participation.** Memory is optional at
  enablement; no other skill requires its review method or names a memory command; AGENTS names
  the memory area only in its area map, not in the Start/Finish boot. Under ADR 0050, enabling
  memory contributes only the generated read-only `memory list` startup row and `memory check`
  finish row; AGENTS carries out the generic finish view and reads the memory owner README. There
  is no `memory show` command, no new review command, and no global check reminder. Stronger
  automation would be a harness extension, outside the template.
- **Files and validation.** `.agents/memory/recalls/<session>.md` is a per-session directory under
  the memory area, not a single global `recalls.md`: per-session isolation keeps concurrent search
  and tick writes from sharing one writable file. `memory check` validates recall files and the
  uses ledger strictly (shape, real non-future dates, session and entry references, duplicates in
  recall rows, empty values). `memory use` rejects blank values, literal pipes and structurally
  invalid entries.
- **Lifecycle is unchanged.** `tools/memory/stm.md` keeps states `candidate`, `verified`, `retired`
  and events `verify`, `reverify`, `revise`, `retire`, `revive`; `use` remains a citation, not a
  state, and recall/tick are not memory-entry transitions. The STM guards and invariants document
  the citation tick and recall recording side effects.

## Rationale

- A single rank rule is easier to explain and test than three divergent orders, and it keeps the
  existing decision that uses drive ranking rather than abolishing it.
- Search results are locators; adding line numbers, limits or totals invites citing a snippet
  instead of reading the entry. All-words-first gives the most relevant locator without pretending
  to rank evidence.
- A persisted recall checklist makes the omission visible without pretending a read is a use.
  Ticking reviewed-unused entries removes repeated analysis; citing a used entry remains an
  explicit, auditable act.
- Per-session checklists and session-id filenames match the session's identity and write isolation.
  A global editable file would mix review state across sessions and create shared-write races; a
  global generated view can be added later if only visibility is needed.
- Extending `memory check` reuses memory's existing review surface. A new command would duplicate
  that surface, add another name for review and put a method into the command layer.

## Consequences

- Callers of `memory search` must supply a session; a sessionless search is a usage error.
- `index.md` order changes when citations, status or last citation dates change; `verified_on`
  affects due checks, not order. `retired.md` keeps `retired_on` first.
- `memory check` output gains a pending-recall note when a session has unticked recalled entries;
  its exit code and `check(ctx)` problems are unaffected. Memory reads/writes `recalls/` and validates
  it; archive and template sync treat the directory as instance content.
- ADR 0007's view-order rule stays as a general principle, but its memory-index order and ADR
  0011's "no consult/read log" clause are superseded by this decision. ADR 0010's lifecycle and
  ADR 0011's citation principle remain: a use is still an explicit citation and the only ranking
  signal.
- The uses ledger is checked more strictly; existing valid rows remain valid.
- ADR 0030 fixes a citation's natural key and declines retraction; legacy duplicate rows are
  reported by `BEHAVE-3`, and the local `uses.md` is empty.

## Revisit when

- a repeatable use signal can be verified without self-report, or a harness hook can honestly
  observe use;
- recall review needs to span sessions or a global recall view is required;
- citation ranking no longer answers the index's question, or a second ranking signal is proposed;
- per-session files become too numerous for a generated global overview.
