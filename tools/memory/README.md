# memory — tool, optional portable semantic memory

Memory owns `.agents/memory/`: entries, the citation ledger, session recall checklists, and the
generated index and retired views. It is an optional single-protocol tool, gated by
`[tools.memory].enabled`; when disabled the kernel does not discover it.

The protocol manifest is [protocol.toml](protocol.toml), its companion matrix is
[stm.md](stm.md), and the general contract is
[`docs/reference/memory-protocol.md`](../../docs/reference/memory-protocol.md). Kinds and sources
are registered adapter contracts, not protocols.

## Start

`memory list` is optional-tool startup step 25 when memory is enabled: `python tools/tools.py
startup` prints `python tools/tools.py memory list` at order 25 with this owner pointer. The
command is read-only and prints the generated active index (or the retired view with `--retired`);
read the index before deriving. If `index.md` is missing, run `python tools/tools.py memory index`
as an administrative regeneration before reading; `memory index` is not a startup step. When the
task matches its triggers, load the [memory-lifecycle skill](../../.agents/skills/memory-lifecycle/SKILL.md):
search before deriving, read full entries before relying on them, and use an entry only if it
changes a decision. Startup itself performs none of that work: it neither searches, cites, writes
nor records or ticks a recall, and it never assumes an entry is reusable. A failed startup step
is reported to the owner and followed in this README; do not skip it or claim success.

## Finish

`memory check` is optional-tool finish step 20 when memory is enabled: `python tools/tools.py
finish` prints `python tools/tools.py memory check` at order 20 with this owner pointer. Before
running `finish` (therefore before its order-10 `check`), complete any task-triggered memory
write, revision or verification and run `python tools/tools.py memory index` after an entry or
citation change so the views are current. If a correction or reusable claim arose, follow the
[memory-lifecycle skill](../../.agents/skills/memory-lifecycle/SKILL.md) to write or revise it and
follow the skill's verification and `Done when` rules; a candidate with a re-runnable next step is
allowed when evidence cannot be re-run. Then run the finish view and review every pending recall
that `memory check` lists for this session. Open each listed entry in full: if it changed a
decision, call `memory use`; if not, tick its recalled line. That citation, tick or resulting
`memory index` writes after the order-10 `check`; rerun `python tools/tools.py finish` before
reporting so the final closure gate validates the final tree. `memory check` only reads and
reports; it never writes an entry, citation, recall or tick. Index regeneration is an
administrative step, not a finish step. Report a failed finish step to the owner and follow this
README; do not skip it or claim success. When memory work was done, meet the memory-lifecycle
`Done when` conditions before reporting and name any unmet condition.

## Shape

```text
tools/memory/
  tool.toml           protocol = "protocol.toml"; engine commands
  protocol.toml       memory-entry protocol: states, fields, views, commands, contracts
  stm.md              lifecycle matrix (memory-entry)
  memory.py           fixed engine: protocol, kind/source registries, commands, check
  memory_entry.py     fields, structured body, lifecycle, validation
  memory_views.py     index, retired, search, citations
  memory_recalls.py   session recall checklists and review state
  README.md
  kinds/<kind>/
    kind.toml         kind contract: sections, evidence_sections
    adapter.py        validate(entry, engine)
    README.md         kind policy, template, evidence rules
  sources/<source>/source.toml
```

The engine is fixed; kinds own the content sections, sources own the evidence shape. A kind or
source variant that does not satisfy its contract is a load-time failure: only compliant adapters
register. Kinds are registered under this one root; an instance may add a kind without changing the
engine.

## Commands

Engine commands (`tool.toml`):

```text
memory list [--retired]
memory index
memory check [--all]
memory sources
memory search <word>...
```

`memory search` requires a session and is a mutating command: the hits are recorded in the current
session's recall checklist. It never writes `uses.md`.

Protocol commands (`protocol.toml`):

```text
memory use <entry> --decision ... --evidence ...
memory verify <entry>
memory reverify <entry>
memory revise <entry>
memory retire <entry> --reason ...
memory revive <entry>
```

- `list` reads the generated view; it is the read-only optional-tool startup step 25 when memory
  is enabled. `index` regenerates both views and is administrative, never a phase step.
- `sources` prints the generated source selection tree.
- `use` appends a citation to a verified active entry; the session must resolve through the session
  ledger. It also ticks the matching recall line in the current session's checklist, if the entry
  was recalled. A citation is keyed by `(entry, session, decision)`; a duplicate is refused, while
  repeated use for another decision or session is allowed.
- verify/reverify/revise/retire/revive change lifecycle status; mutating commands regenerate the
  views. The lifecycle is owned by [stm.md](stm.md).
- `search` searches names, triggers and bodies of all entries; it reports matches in the shared
  rank order with `[kinds]`, `[retired]` when applicable, and `[cited N]`. The displayed line
  prefers a body line containing every query word, then the first body line containing any query
  word, then the H1 title. A search with no matches prints `memory search: no matches`, exits 0 and
  records no recall. The search line is a locator, not evidence: always read the full entry.
  `search` requires a session and records recalled entries, so it is a task-triggered command,
  never a phase step.
- `memory check` is the read-only optional-tool finish step 20 when memory is enabled. It reports
  problems, never-cited verified entries, pending recalled entries for the current session
  (`memory: recalled this session without a citation (N)`), and what `HIST` could not verify, then
  ends with `memory check: N problem(s)`. It writes nothing.

The only phase commands are read-only `memory list` (startup step 25) and `memory check` (finish
step 20). `search`, `use`, `verify`, `reverify`, `revise`, `retire`, `revive` and `index` are
task-triggered or administrative and are never phase steps; `sources` is a read convenience.
Startup never searches, cites or writes, and finish never writes automatically. See the
[Start and finish lifecycle](../../docs/reference/lifecycle.md).

## Entry format

Each entry is `entries/<kebab-name>.md`. The YAML frontmatter has exactly nine fields:

```text
kinds, primary_kind, status, source, triggers, verified_on, verified_by, retired_on, retired_reason
```

`kinds` are all registered kinds, strictly in kind order; `primary_kind` is required, must be
registered, and must also be one of `kinds`. The primary kind owns the body sections, the evidence
sections and the kind adapter; every other value in `kinds` is a tag only and is not validated by
that kind's adapter. There is no `tag` field on a kind.

The body is:

```markdown
# <claim> — YYYY-MM-DD

**Prevents:** the wrong decision this entry stops.

## <primary kind section 1>
...
## <primary kind section n>
...

**Former claim:** the belief this entry replaced.   (optional; required by revise)
```

- `Prevents` is a record-level line after the H1; it is the write gate.
- The H2 sections are exactly the primary kind's declared `sections`, in order, all required and
  non-empty. There are no optional content sections.
- `Former claim` is an optional record-level line after the sections; `memory revise` requires it.
- Evidence is not a section. The primary kind declares `evidence_sections`; the source's
  `evidence_checks` run on those sections only. Reviewers re-run the proof there.
- Related entries are inline relative Markdown links in the kind sections; `memory check` validates
  their targets. There is no separate `Related` section.
- Reserved section names are `Prevents`, `Former claim`, `Evidence` and `Related`.
- H3 headings are allowed inside sections; tables and code blocks are allowed. Body prose is
  English; trigger words and verbatim evidence keep their source language.

The four registered kinds:

| Kind | Sections | Evidence sections |
|---|---|---|
| warning | When it applies / Symptoms / Mechanism / What to do | Symptoms, Mechanism, What to do |
| concept | Mechanism / Examples / Failure modes / Limits | Examples, Failure modes |
| precedent | Context / Options / Decision / Consequences / Revisit when | Context, Consequences |
| preference | Rule / Scope / Why / Exceptions | Why |

Each kind's policy and template live in `kinds/<kind>/README.md`. The authoring reference is
`.agents/skills/memory-lifecycle/references/entry.md`.

The older single-line `Prevents/When/Why/Do` + `Evidence:` body is no longer accepted; migrate an
entry by moving its four answers into the primary kind's sections and its evidence into the
evidence sections.

## Recall checklists

`memory search` records each hit in `.agents/memory/recalls/<session>.md`, named directly by the
session id. Each file is a session checklist, not a generated view and not an append-only ledger:

```markdown
# Recalls — session-...

Session recall checklist; one line per entry shown by `memory search`.
`[ ]` unreviewed; `[x]` reviewed (cited or judged unused). Read the full entry before ticking.

- [ ] 2026-12-15 — a-fact-copied-by-hand-drifts
- [x] 2026-12-15 — a-capability-belongs-in-files-and-verbs
```

- One line per session-entry; the date is the first recall date. Query, source, rank and citation
  count are not stored.
- `memory search` appends unticked lines for entries not already listed; if the current session
  already cited an entry, its new line is ticked immediately. A repeated search adds no duplicate.
- `memory use` ticks the matching line. After reading a full entry that did not change a decision,
  tick its line. Ticked entries are never listed as pending again.
- `memory check` lists unticked, verified recalled entries that the current session has not cited,
  in shared rank order with names and kinds. This is a note, not a failure; a session without a
  session id skips the pending note. The memory-lifecycle skill owns the method: run `memory check`
  before stopping and review every pending entry.
- Recalls are not uses and never affect ranking, index views or citation counts. The checklist is
  session working state; `uses.md` remains the append-only record of citations. Review state is
  editable in place (`[ ]` -> `[x]`); rows are not deleted.

The checklist is keyed by session and kept out of one shared file on purpose: every session's
search and review writes only its own file, so concurrent sessions cannot overwrite each other's
recall state. `uses.md` remains global because citation counts rank entries across sessions.

## Kind contract

`kinds/<kind>/kind.toml`:

```toml
schema = 2
surface = "memory"
surface_api = 1
kind_contract = 1
kind = "warning"
order = 10
summary = "A silent failure and how to recognize it."
description = "A failure mode with observable symptoms, a specific response and proof."
use_when = "A failure can be recognized before it causes the wrong decision."
entry = "adapter.py"

sections = ["When it applies", "Symptoms", "Mechanism", "What to do"]
evidence_sections = ["Symptoms", "Mechanism", "What to do"]
```

A kind registers only when: its manifest is valid; `sections` are non-empty, unique and free of
reserved names; `evidence_sections` is a non-empty subset; `adapter.py` exists and exposes
`validate(entry, engine)`; `README.md` exists; order is unique. There is no `tag` field. Custom
kinds live under `tools/memory/kinds/<kind>/` and are discovered by the fixed engine; the four
core kinds cover the template. A kind is the content axis; a kind with its own lifecycle would be
a protocol, not a kind.

## Source contract

`sources/<source>/source.toml`:

```toml
schema = 2
surface = "memory"
surface_api = 1
source_contract = 1
source = "repo"
order = 30
when = "it is a committed artifact in a repository"
summary = "A repository artifact anchored to a commit."
description = "..."
evidence_checks = [
  { name = "path", pattern = 'path:[^\s]+', message = "repo evidence needs path:..." },
]
```

- Only compliant sources register: valid manifest/contract, unique order, when/summary/description,
  compilable `evidence_checks`; an optional `adapter.py` exposes `validate(entry, engine)`.
- `evidence_checks` run on the primary kind's evidence sections; check does not execute commands or
  fetch URLs.
- A source exists only if it has its own re-verification protocol. `native` is not a source:
  import must map back to user / agent / repo / doc / web.

## Views and citations

- `index.md` lists active entries (`candidate` and `verified`) in the shared rank order: citation
  count descending, then status (`verified`, `candidate`, `retired`), then last citation date
  descending, then name ascending. `verified_on` is a review clock, not a sort key. When active
  entries exist its table is `| Entry | Kinds |`: entry name in backticks, kinds plain and
  comma-separated in kind order (for example `warning, concept`). With no active entries it
  writes no table — generated header and kind legend only. The index does not display citation
  counts and has no State column.
- `retired.md` lists retired entries (`retired_on` descending, then the same rank order) as
  `| Entry | Kinds | Retired on |`: entry name in backticks, kinds plain, `retired_on` raw. With
  no retired entries it writes no table — header and legend only.
- Both views use the shared plain-text `lib.table_row`/`lib.table_cell` grammar (cells one line,
  whitespace collapsed, raw backslashes then pipes escaped, no truncation); see
  [view-format](../../docs/reference/view-format.md). The table presentation is ADR 0051; rank
  order, legend and counts are unchanged.
- `search` uses the same rank order across all statuses; retired hits carry `[retired]`.
- `uses.md` is an append-only citation ledger: `date | entry | session | decision | evidence`.
  A citation's identity is `(entry, session, decision)`: decision comparison collapses whitespace
  and casefolds, while the stored decision collapses whitespace and keeps its case; evidence is
  not part of the key. Repeated use of an entry is allowed for another decision or session, and
  one decision may cite several entries. `memory use` appends one row; duplicate keys, blank
  values, literal pipes, multi-line evidence and structurally invalid entries are refused.
Sessions resolve through the workspace session registry.
- `uses.md` is not retracted: a citation records that the entry was used for that decision at that
  time, and retirement, revival or a later reversal does not remove it. There is no `memory unuse`
  command or retraction format; editing the ledger is outside the append-only contract.
- `memory check` rejects malformed rows, empty fields, invalid or future dates, missing references
  and duplicate `(entry, session, decision)` keys (`BEHAVE-3`, naming the first line). Citation
  count, last citation date and never-cited count use distinct keys, so duplicate rows never
  inflate rank. `memory check` reports verified entries with zero citations as a note.

## Checks

`python tools/tools.py memory check` validates the protocol, kinds, sources, entries, kind/source
contracts, lifecycle fields, review due dates, source evidence patterns, inline links, sessions,
uses rows, recall checklists and the generated views. Rule families follow the workspace invariant
convention; check cites the family and number. Findings and notes go to stdout; the `HIST` caveat
comes before the final `memory check: N problem(s)` summary (exit 1 when there are problems). The
tool declares `protocol = "protocol.toml"`, so the repository `PROTO-*`/`STM-*` gates also cover the
protocol/STM pair. The aggregate `python tools/tools.py check` includes memory area problems;
pending recall notes are printed only by `memory check`, never by the aggregate check.

## Enablement

See the [optional-tool policy](../../docs/reference/optional-tools.md).

### Effects

- Adds the `memory` commands and the owner of `.agents/memory/`.
- Adds read-only phase steps while enabled: `memory list` as startup step 25 and `memory check`
  as finish step 20 (in ascending order, after `handbook routes` and after `check` respectively).
  Enabling does not run them, search, cite, write or record a recall, and never assumes an entry
  is reusable; the phase steps are read-only reads/validation only. Disabling removes both rows
  from the generated views. No footer, config phase switch or phase STM is added; see the
  [Start and finish lifecycle](../../docs/reference/lifecycle.md).
- `memory index` creates the area, the generated `index.md` and `retired.md` views, and an empty
  citation ledger (`uses.md`). Entries are authored under `.agents/memory/entries/`; the recall
  directory appears with the first recorded `memory search`.
- Enabling creates no entries, uses or recall checklists. Entries, the ledger and recall checklists
  are authored data; generated views are regenerated by `memory index`.
- `review_days` sets the review window for verified entries; `max_entry_bytes` is a safety bound
  on entry size, not a routing rule. A longer artifact belongs in docs or a skill because its
  ownership differs.
- Disabling removes the commands and both phase rows (startup 25 `memory list`, finish 20
  `memory check`) but leaves the area, entries, ledger, recall checklists and views on disk; they
  are ignored while disabled. No state protocol is registered and no other tool's records
  change. Memory rules are owned by the memory-lifecycle skill and this tool; other skills do not
  require memory. When memory is enabled, the generic workspace lifecycle includes only the
  read-only `memory list` startup row and `memory check` finish row; the workspace contract carries
  those generated rows without naming memory in the Start/Finish boot. This is conditional phase
  participation, not enablement becoming use.

### Enable

After the owner explicitly chooses to enable it, set:

```toml
[tools.memory]
enabled = true
review_days = 30
max_entry_bytes = 8192
```

Then run:

```text
python tools/tools.py memory index
python tools/tools.py memory check
python tools/tools.py check
```

Enabling does not author an entry, use or recall checklist.

### Verify

- `python tools/tools.py spec` lists the memory commands.
- `python tools/tools.py startup` prints `memory list` at order 25, and
  `python tools/tools.py finish` prints `memory check` at order 20; both carry
  `tools/memory/README.md#start` / `#finish` owner pointers.
- `.agents/memory/index.md`, `.agents/memory/retired.md` and `.agents/memory/uses.md` exist;
  `python tools/tools.py memory list` and `memory list --retired` succeed with no entries.
- `python tools/tools.py memory check` and `python tools/tools.py check` exit 0.
- A failure signal is a missing generated view or ledger, a check problem, memory still absent
  from `spec` after the config edit, or either phase row missing from the generated views or
  pointing at the wrong owner.

### Disable and roll back

After the owner chooses to disable it, set (keeping the other settings in place):

```toml
[tools.memory]
enabled = false
```

Then run the finish view (`python tools/tools.py finish`); its order-10 `check` must exit 0. The
kernel stops discovering the commands; entries, ledger, recall checklists and generated views
remain on disk and are ignored; both phase rows disappear from `startup` and `finish`. Remove the
area only if the owner deliberately chooses to discard those records; nothing deletes it
automatically. Re-enabling follows the **Enable** steps again and restores both rows.
