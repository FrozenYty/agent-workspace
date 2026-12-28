# Memory protocol standard

Memory is the second protocol surface: one single protocol, `memory-entry`, with registered kind
and source contracts. It is optional and disabled in the public template; when enabled it owns
`.agents/memory/` (entries, citation ledger, session recall checklists, generated index and
retired views). The general protocol rules are in [protocol.md](protocol.md); this page owns the
memory-specific record, contracts, entry body, commands and checks.

## Files and posture

```text
tools/memory/
  tool.toml              protocol = "protocol.toml"; engine commands
  protocol.toml          memory-entry manifest: states, fields, views, commands, contracts
  stm.md                 companion matrix for memory-entry
  memory.py              fixed engine
  memory_entry.py        record fields and structured body
  memory_views.py        generated views, search, citations
  memory_recalls.py      session recall checklists and review state
  kinds/<kind>/
    kind.toml            kind contract
    adapter.py           validate(entry, engine)
    README.md            kind policy and template
  sources/<source>/source.toml
```

`tool.toml` declares `protocol = "protocol.toml"`; `protocol.toml` declares
`protocol = "memory-entry"` and `stm = "stm.md"`. The protocol has no prefix: the entry filename
stem is its identity (`identity = "name"`). Kinds and sources are registered adapter contracts;
they are not protocols and carry no STM. A kind that needs its own states or transitions would be a
protocol instead. Custom kinds register under the one root `tools/memory/kinds/`; the engine is
fixed, and the four core kinds are the template's set.

The memory area contains:

```text
.agents/memory/
  entries/<name>.md          memory records
  uses.md                    append-only citation ledger
  recalls/<session>.md       per-session recall checklists
  index.md                   generated active view
  retired.md                 generated retired view
```

`recalls/<session>.md` is keyed directly by the session id, not by a second allocated id: the
session is already a durable identity in the session registry and in `uses.md`. It is a session
working checklist, not a generated view and not an append-only ledger; `uses.md` remains the
append-only record of citations.

## Frontmatter

The frontmatter has exactly nine fields, with `primary_kind` after `kinds`:

```text
kinds, primary_kind, status, source, triggers, verified_on, verified_by, retired_on, retired_reason
```

- `kinds` is a non-empty list of registered kinds in strict kind order, without repeats.
- `primary_kind` is required, registered, and one of `kinds`. It owns the body sections, the
  `evidence_sections` and the kind adapter.
- Every other value in `kinds` is a tag only: it is displayed in the generated views' kinds
  column and in `[kinds]` on search and pending-recall lines, and is not validated by that kind's
  adapter. There is no `tag` field on a kind.
- `status` is `candidate`, `verified` or `retired`; `verified_by` and citation sessions resolve
through the workspace session registry. `retired_on` is the terminal time.
- There is no `review_by`: the due date is derived from `verified_on` (or the H1 date) plus
  `review_days`.

## Body

```markdown
# <claim> — YYYY-MM-DD

**Prevents:** the wrong decision this entry stops.

## <primary kind section 1>
...
## <primary kind section n>
...

**Former claim:** the belief this entry replaced.   (optional; required by revise)
```

- `Prevents` is a record-level line after the H1 and is required; it is the write gate.
- The H2 sections are exactly the primary kind's `sections`, in order, all required and non-empty.
  There are no optional content sections. H3 headings, lists, tables and code blocks are allowed
  inside a section.
- `Former claim` is a record-level line after the sections; `memory revise` requires it. The old
  belief is never kept as a body section.
- Reserved section names are `Prevents`, `Former claim`, `Evidence` and `Related`; they may not be
  kind sections.
- **Evidence is a role, not a section.** The primary kind declares `evidence_sections`; the
  registered source's `evidence_checks` run only on those sections. A reviewer re-runs the proof
  there. `memory verify` and `memory check` use the same sections. Examples or reasoning in a
  non-evidence section do not satisfy a source check.
- Related entries are inline relative Markdown links inside the relevant kind section; `memory
  check` resolves them. There is no `Related` section or relation field.
- Body prose is English; `triggers`, code and verbatim evidence quotes keep their source language.
- The previous single-line `Prevents/When/Why/Do` + `Evidence:` body is not accepted. Migrate an
  entry by moving its answers into the primary kind's sections and its proof into the evidence
  sections.

The four built-in kinds and their evidence roles:

| Kind | Sections | `evidence_sections` |
|---|---|---|
| warning | When it applies / Symptoms / Mechanism / What to do | Symptoms, Mechanism, What to do |
| concept | Mechanism / Examples / Failure modes / Limits | Examples, Failure modes |
| precedent | Context / Options / Decision / Consequences / Revisit when | Context, Consequences |
| preference | Rule / Scope / Why / Exceptions | Why |

A detailed event is not a fifth kind: the reusable conclusion picks warning, concept, precedent or
preference, and the event narrative and logs live in that kind's sections and evidence sections.
If one event yields several kinds of claim, split the entries and link the primary one with inline
links.

## Lifecycle and commands

The matrix is [stm.md](../../tools/memory/stm.md). It owns the single record lifecycle:

```text
# matrix: memory-entry
initial: candidate
states: candidate, verified, retired
events: verify, reverify, revise, retire, revive
```

`retired` is not terminal: `revive` returns it to `candidate`. `use` is a citation, not a state
transition; it is allowed only while verified. `revise` requires a `Former claim` line and clears
verification. `retire` needs a reason. The review clock is a check invariant, not a transition.

`search` records recalled entries in `recalls/<session>.md`, and `use` ticks the matching recall
line; neither is a memory-entry state transition. Recall review state (`[ ]` / `[x]`) belongs to
the session checklist and is not part of the STM matrix. The matrix is unchanged because the
lifecycle states and events are unchanged; its guards and invariants describe the citation and
recall side effects.

Engine commands (`tool.toml`): `list`, `index`, `check`, `sources`, `search`. `search` requires a
session, mutates the current session's recall checklist, and never writes `uses.md`. Protocol
commands (`protocol.toml`): `use`, `verify`, `reverify`, `revise`, `retire`, `revive`. The protocol
commands are single-protocol commands and are exposed unprefixed through `extra_commands()`.

## Kind contract

A kind registers only when `kind.toml` declares `schema = 2`, `surface = "memory"`,
`surface_api = 1`, `kind_contract = 1`, identity/order/summary/description/use_when,
`entry = "adapter.py"`, non-empty unique `sections`, non-empty `evidence_sections` that is a subset
of the sections, no reserved section names, an existing `adapter.py` with `validate(entry, engine)`,
and a `README.md` policy. There is no `tag` field. Registration is a load-time failure if any
requirement is missing.

`precedent` validates that `Options` lists at least two considered options. Other kinds may add
checks through their adapter; the engine owns the common body shape, evidence and source checks.
Secondary kinds in `kinds` are tags and do not run their adapters; only `primary_kind` owns the
body and validator.

## Source contract

A source registers only when `source.toml` declares `schema = 2`, `surface = "memory"`,
`surface_api = 1`, `source_contract = 1`, unique order, `when`, `summary`, `description`, and
compilable `evidence_checks`; an optional `adapter.py` exposes `validate(entry, engine)`. Checks run
on the primary kind's evidence sections; check never executes commands or fetches URLs. A source
exists only when it has its own re-verification protocol; `native` is an import origin, not a source.

## Views, ledgers and history

- **Rank order** is shared by `index.md`, `retired.md`, `memory search` and pending recall notes:
  citation count descending, then status (`verified`, `candidate`, `retired`), then last citation
  date descending, then name ascending. `verified_on` is the review clock and does not sort.
  Citation count and last citation date derive from distinct `(entry, session, decision)` keys;
  duplicate rows are ignored for those derivations and reported by `memory check`.
- `index.md` lists active entries (`candidate` and `verified`) in rank order as a Markdown table
  `| Entry | Kinds |`, with the entry name in backticks and kinds plain and comma-separated in kind
  order; it does not display citation counts and has no State column. `retired.md` lists retired
  entries by `retired_on` descending, then rank order, as `| Entry | Kinds | Retired on |`.
  Both views keep the generated header and kind legend, and both write no table at all when they
  have no rows. Neither is a ledger; see [view-format](view-format.md) for the shared cell grammar
  and [ADR 0051](../decisions/0051-generated-record-views-are-tables.md) for the presentation
  decision (rank order and legend are unchanged).
- `uses.md` is an append-only citation ledger: `date | entry | session | decision | evidence`.
  A citation's identity is `(entry, session, decision)`. The decision comparison collapses
  whitespace and casefolds; stored decision text collapses whitespace and keeps its case. Evidence
  is not part of the key. Repeated use of an entry is allowed when the decision or session differs;
  one decision may cite several entries. `memory use` appends one row; sessions resolve through the
workspace session registry. A use is allowed only for a structurally valid verified entry; blank
  values, literal pipes, multi-line evidence and duplicate `(entry, session, decision)` keys are
  refused. A duplicate refusal names the existing date and makes no change.
- **Citations are not retracted.** A citation records that the entry was used for that decision at
  that time; retirement, revival, decision reversal or a later re-wording does not remove it.
  There is no `memory unuse` command or retraction format; editing a ledger row is outside the
  append-only contract. The decision and its rationale are in ADR 0030.
- `memory check` rejects malformed rows, empty fields, invalid or future dates, missing references
  and duplicate `(entry, session, decision)` keys (`BEHAVE-3`, naming the first line). It does not
  auto-delete duplicate rows; the write guard prevents new ones.
- `recalls/<session>.md` is the session's recall checklist:

  ```markdown
  # Recalls — session-...

  Session recall checklist; one line per entry shown by `memory search`.
  `[ ]` unreviewed; `[x]` reviewed (cited or judged unused). Read the full entry before ticking.

  - [ ] 2026-12-15 — a-fact-copied-by-hand-drifts
  - [x] 2026-12-15 — a-capability-belongs-in-files-and-verbs
  ```

  One row per session-entry, with the first recall date and the entry name; no query, source, rank
  or citation count is stored. `memory search` appends unticked rows for new hits and ticks a new
  row immediately when the session already cited the entry. `memory use` ticks the matching row.
  The agent ticks a row after reading the full entry and finding that it did not change a decision.
  Ticked rows are never pending again; rows are not deleted. The file is a persistent working
  checklist, not an append-only audit ledger. `memory check` validates every recall file: session
  id filename and registry membership, H1, row shape, real non-future date, existing entry, no
  duplicate, and no unknown files.
- `memory check` prints a note, not a failure, for the current session's unticked recalled entries
  that are verified and not yet cited by that session, in rank order with names and kinds. Ticked
  entries and entries cited by the session are excluded. The note line is
  `memory: recalled this session without a citation (N)`, followed by indented `- <name> [kinds]`
  rows. Without a session id, the pending note is skipped; area validation still runs. Findings
  and notes precede the `HIST` caveat and the final `memory check: N problem(s)` summary.
- `memory search` output is a locator: `name [kinds][ [retired]] [cited N] — <line>`, where the
  line prefers a body line containing every query word, then the first body line containing any
  query word, then the H1 title. `[cited N]` is always shown, including `0`. There are no line
  numbers, limits or match totals; the entry must be read in full. No match prints
  `memory search: no matches` on stdout, exits 0 and records no recall.
- Entries are revised in place with `Former claim`; retired entries are kept. Git is the history
  evidence for entries and uses. `memory check` reports what `HIST` could not verify; recall
  checklists are session working state and are not claimed append-only.

## Checks and rule IDs

Memory check cites the shared families; the protocol/STM pair is also covered by the repository
`PROTO-*`/`STM-*` gates. The memory area adds:

| Family | Examples |
|---|---|
| PLACE | entry filename/name, entries directory, recall filenames, views/ledger |
| SHAPE | nine fields, H1/date, Prevents/Former claim lines, kind sections, evidence sections, source patterns, size, inline links, recall row shape and ticks, uses row shape |
| REF | registered kind/source, `primary_kind` membership, section references, sessions, links, recall/use entries |
| GEN | generated index/retired match a fresh run |
| BEHAVE | lifecycle field invariants, review due, citations only while verified, duplicate citation keys, `primary_kind` ownership |
| OPTION | precedent options count |
| HIST | uses ledger append-only; entries not deleted or renamed |

The kind and source contracts are also load-time checks. A green `memory check` reports
never-cited verified entries, pending recalled entries for the current session and unverified
`HIST` rules as notes, not failures. The aggregate `python tools/tools.py check` includes memory
area problems (including malformed recall/uses rows) but never prints session-scoped pending notes.

## Optionality and ownership

Memory is optional. Its rules live only in memory-owned surfaces: this reference, the memory tool
and its README, the memory-lifecycle skill and its entry reference, and memory command output.
No other skill requires the memory review method or names a memory command; `AGENTS.md` names the
memory area only in its area map, not in the Start/Finish boot; the aggregate check does not print
recall notes. Since [ADR 0050](../decisions/0050-two-phase-lifecycle.md), an enabled memory tool
contributes the read-only `memory list` startup row and `memory check` finish row to the generic
generated views; AGENTS carries out every finish step and reads its owner `## Finish`. That makes
the review command conditionally part of the closure workflow without making memory use
unconditional or putting the review method in another skill: the memory-lifecycle skill still owns
search, writing, citation and tick procedure, and `memory check` lists pending recalls for the
session. There is no automatic workspace-wide enforcement or harness hook; stronger reminder or
automation would be a harness extension outside the template. Memory never adds itself to an
unrelated workflow; its phase rows appear only when the owner enabled it and remain read-only.

## Size

`max_entry_bytes` is a safety bound (default 8192), not a routing rule: a detailed event or
precedent may use the full budget. A larger artifact belongs in docs or a skill because its
ownership differs, not because of a number.

## Adding a kind or source

1. Add `kinds/<kind>/kind.toml`, `adapter.py` and `README.md`; declare sections and
   `evidence_sections`, write the template and evidence rules. Do not add a `tag` field.
2. Or add `sources/<source>/source.toml` with its re-verification checks; add an adapter only if the
   checks need code.
3. Run `python tools/tools.py memory index`, `memory check`, `python tools/tools.py check` and
   pytest. A non-compliant adapter does not register.
