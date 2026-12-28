# 0051 — Generated record views are tables

- **Status:** Accepted
- **Date:** 2026-12-28
- **Supersedes:** —
- **Superseded by:** —

> Amends the presentation clause of
> [ADR 0039](0039-state-views-are-compact-attention-ordered-indexes.md) and the view-line sentence
> of [ADR 0038](0038-task-and-handoff-are-independent-protocols.md): state `current` and `history`
> items are now table rows. The view item fields, attention ordering, section order and Counts
> semantics of ADR 0039 are unchanged. Also extends the memory view presentation in
> [ADR 0029](0029-memory-ranks-by-use-and-records-session-recalls.md) without changing its rank
> order, search line or recall checklist, and the handbook and tmp views described in
> [ADR 0019](0019-handbook-is-self-registering.md) and the [tmp README](../../tools/tmp/README.md).
> The complete current grammar is [view-format.md](../reference/view-format.md).

> Amended by [ADR 0053](0053-roles-hold-tenure-events.md): identity's views are role/offer and
> tenure tables (`Active roles`, `Open offers`, `Tenures`); the table families, cell grammar and
> empty-view rules are unchanged.

## Context

Generated views had drifted into two presentations without a rule. `tmp/index.md`, the handbook
`index.md`/`routes.md` and the knowledge catalog `index.md` were tables; the state
`current`/`history` views, the identity views and the memory `index`/`retired` views were flat
`- […] …` lines. Each line view was legible on its own, but a reader scanning several records
could not compare status, ID, title and time in columns, and each tool had invented its own
separator, escaping and empty-state behaviour.

Escaping was scattered per renderer. Workspace `tmp` replaced pipes but not newlines; handbook
escaped pipes but not whitespace collapses; knowledge catalog titles had a link-text helper and
its tmp index used a local `_table_cell`; the shared helper did not exist. A title or trigger
with a pipe, a newline or leading/trailing spaces could break a row or differ between views, and
a raw backslash next to a pipe (`\|`) was ambiguous unless backslashes were escaped before pipes.
The empty state was also ad hoc: some index renderers wrote a header and separator with no rows,
while the knowledge catalog wrote `- none yet`. The owner's stated preference is consistency,
favoring table views like `tmp/index.md` wherever the content is a record inventory.

The content that must stay legible is not all the same kind. A state row is four short fields; a
memory entry row is a name and its kinds; a handbook route is key, ID, path and trigger. But the
knowledge `contents.md` and topic pages carry a long editorial summary that is the catalog gist
for a reader scanning chapters, memory `recalls` is a per-session `[ ]`/`[x]` working checklist,
`memory uses`/`sessions`/`journal events.tsv` are append-only ledgers with existing exact
headers, and command output (`handbook routes`, searches, lists, help) is a copyable interface
with its own layout. A blanket "everything is a table" rule would damage those.

Alternatives considered and rejected:

- **Table everything**, including the knowledge `contents.md`/topic summary lists, memory recall
  checklists, stable ledgers and command output. Long summaries would be truncated or cramped,
  recall rows are a checklist, ledgers have exact append interfaces and command output is
  copyable text. Naming them as families records the exceptions instead of leaving accidental
  gaps.
- **Leave the line format** and only fix escaping locally. Cheapest in the short term, but it
  leaves the inconsistency the owner named, keeps separate escaping paths and preserves
  header-only empty tables.
- **Per-view bespoke tables** so each renderer defines its own columns, helper, escaping and
  empty text. That repeats the drift this decision removes and makes every future view a new
  local convention.
- **Change the data to fit the tables** — for example add a State column to the memory index or
  shorten titles. That changes the record contract and needs its own schema decision and
  migration; a view presents only the fields it already showed.

## Decision

1. **Record inventory and index views are Markdown tables; the other families keep their own
   shape.** [view-format.md](../reference/view-format.md) is the normative list. In short:
   - **A — record inventory / index:** state `current.md` and `history.md`, identity `current.md`
     and `history.md`, memory `index.md` and `retired.md`, handbook `index.md` and `routes.md`,
     `tmp/index.md`, and knowledge catalog `index.md` and `terms.md` are tables with the exact
     columns in the reference.
   - **B — narrative catalog list:** only knowledge `contents.md` and `topics/<topic>.md` stay
     lists (linked title, summary, date). The long summary is the catalog gist; a table would
     truncate it or make a paragraph a cell.
   - **C — stable append-only ledger:** memory `uses.md`, `.agents/sessions.md` and knowledge
     `vault/library/journal/events.tsv` keep their exact existing lowercase headers and schemas;
     they are not re-rendered through the inventory grammar.
   - **D — working checklist:** memory `recalls/<session>.md` keeps its `[ ]`/`[x]` task-list
     rows.
   - **E — instruction / command view:** `startup`, `finish`, `handbook routes` stdout,
     `handbook list`, `tmp list`, `memory sources`, `memory search`, `library list`,
     `library search`, help and `--help` keep blocks or aligned text.
   - **F — machine view:** `spec` JSON, `search --json` where offered and tool caches are not
     Markdown tables.

2. **One shared table grammar.** Every Family A table has a header row, a matching separator and
   one row per item, under the existing section heading and in the existing order. Cells come
   from the shared table helpers in `tools/lib.py` in both templates:
   - `lib.table_cell(value)` is the plain-text rule: whitespace runs (including newlines and
     tabs) collapse to one space, ends are trimmed, a raw `\` is escaped as `\\` and then a `|`
     as `\|`, and nothing is truncated. A raw `\|` in input becomes `\\\|` (three backslashes
     before the pipe), so the backslash stays literal text and GFM still sees one cell.
   - `lib.table_markup(value)` marks a preformatted inline Markdown cell (knowledge `Title` and
     `Topic` links, the bold `Alias`, and the joined entry links in `terms.md`). Markup cells
     keep their inline Markdown and its link/bold escapes; `table_cell` applies only whitespace
     collapse and `|` → `\|` to them before `table_row` joins the row.
   - `lib.table_row(*cells)` renders the row through `table_cell`.

   Every cell is one line and every record is one row. All touched table renderers use these
   helpers; future ones do too.

3. **Exact columns, cell conventions, no new detail.** The columns are listed per view in
   [view-format.md](../reference/view-format.md): state `| Status | ID | Title | Time |` and
   `| Status | ID | Title | Resolved |`; identity `| Identity | Persona | Session | Since |` and
   `| Type | Lease | Identity | From → To | At |`; memory `| Entry | Kinds |` and
   `| Entry | Kinds | Retired on |`; handbook `| ID | Title |` and the new
   `| Key | ID | Page | Reach for it when... |`; tmp `| ID | Kind | Created | Title |`; knowledge
   index `| ID | Title | Verified |`, `| ID | Title | Updated |` and
   `| Topic | Verified entries |`; terms `| Alias | Verified entries |`. No data field is added
   beyond the handbook `Page` column below. IDs, keys, entry names, lease IDs and session IDs
   are in backticks; human titles stay plain or are the existing link; timestamps stay full RFC
   3339; counts and `## State` bullets stay bullets. The knowledge title/topic links and
   `terms.md` alias and joined entry links are `table_markup` cells (the view escapes link
   labels first, then only whitespace and pipes are table-escaped); every other touched cell is
   plain `table_cell` text, including handbook titles and triggers. State and identity rows keep
   the same fields as the old line; memory index gets no State, verified or citation-count
   column.

4. **Handbook routes gains a `Page` column, in the generated view only.**
   `routes.md` rows are key, ID, the code-formatted repo-relative page path
   `.agents/handbook/entries/<page_id>/page.md` and the trigger text. This is the one
   added data column: the generated registry now carries the page location a reader needs to
   open the page. `handbook routes` command output is a distinct copyable interface and is
   unchanged: key/id/path lines, `when:`, `routes: N`, an empty `routes: 0`, and no table. It
   still reads live pages and writes nothing. `handbook list` is unchanged.

5. **Empty inventory tables are prohibited.** State and identity omit a section with no rows
   (and write no table when the view has no rows); memory `index`/`retired` write no table
   (generated header and legend only); handbook `index` and `routes`, `tmp/index.md` and
   knowledge catalog `Verified`/`Drafts`/`Topics` and `terms` write `- none yet`. A Family A
   record-inventory table that is header-only or separator-only is never a valid view. Family C
   stable ledgers keep their append schemas: `memory uses.md` is created as a header-only
   Markdown table and may remain rowless. `state current` and `history` keep their header and
   Counts; identity keeps its Counts; the memory legend is unchanged.

6. **Every other invariant is unchanged.** Section order, item ordering, counts, the generated
   marker, kind legend, link targets and the record/event schemas do not change. State's view
   item contract (`section`, `order`, `status`, `id`, `title`, `time`), attention classes,
   history window and `## Counts` semantics are exactly ADR 0039's; only the renderer's output
   becomes a table. The generated note for `handbook index.md` and `routes.md` becomes
   `do not edit.` for consistency with the other generated views. Knowledge `contents` and
   topics stay lists.

7. **Changing a view is render-only and updates the same artifacts.** Change the renderer and
   helper only when the grammar changes, then [view-format.md](../reference/view-format.md), the
   owner README, any affected protocol README, exact-output tests and migration notes in the same
   change. No record field, event, journal row, config key or schema changes, so no data
   migration is needed; regenerating views (`state fold`, `identity fold`, `memory index`,
   `handbook index`, `tmp index`, knowledge `library index`) is the whole rework.

## Rationale

- An inventory is a set of records with the same short fields. Columns make status, ID, title
  and time comparable at a glance and match `tmp/index.md`, the handbook catalog and the
  knowledge home that readers already know. A line with separators asks the reader to parse
  `—` and `·` to recover the fields.
- One escaping and whitespace rule removes the per-view gaps: a pipe or a newline in a title or
  trigger can no longer break a row or render differently in two views. A single helper is
  cheaper to test than five local variants, and it keeps "one line per record" true without
  truncating content.
- Not everything is a record inventory. The narrative catalog's summary is prose the reader
  scans; memory recalls are a checklist the agent ticks; ledgers are append-only interfaces whose
  exact lowercase headers are part of existing checks and history; command output must stay
  copyable and greppable. Naming families makes those exceptions explicit instead of accidental
  and keeps a future view from re-litigating the same choice.
- The `Page` column closes a real gap in the generated registry: the table becomes a usable
  reading index, while the command output remains the canonical live read. Keeping them separate
  avoids forcing one interface to be both a Markdown document and terminal text.
- A header-only Family A table is a failed view, not an empty result. `- none yet` (or omitting
  the section where the header and Counts already carry the state) is honest and consistent.
  Stable ledgers keep their own append contract and may keep a header without rows.
- The change is a renderer change, so it stays cheap: no record rewrite, no new command and no
  migration. Exact-output tests and the view-format reference lock the new shape.

## Consequences

- Workspace `tools/state/state.py`, `tools/identity/identity_views.py`,
  `tools/memory/memory_views.py`, `tools/handbook/handbook_index.py`,
  `tools/handbook/handbook_routes.py`, `tools/tmp/tmp.py`; knowledge
  `tools/library/library_views.py` and `tools/tmp/tmp.py` render the tables above. Both
  `tools/lib.py` files gain `table_cell`, `table_markup` and `table_row`; the knowledge tmp
  local `_table_cell` is gone, and knowledge library title, topic and alias/link cells use
  `table_markup`. A test covers raw backslashes and `\|` in plain cells so a row stays one
  GFM cell.
- Exact-output tests and generated-view checks lock the table rows, empty states and escaping;
  new tests cover pipes, newlines and whitespace in cells and the knowledge catalog tables. This
  is a reportable view change in both templates, not a data migration.
- `docs/reference/view-format.md` is normative in both templates; the state, memory, library and
  tool READMEs, the state protocol reference and the apply-template-update migrations describe
  the tables and the `Page` column. ADR 0039 and ADR 0038 keep their history with an amendment
  banner; knowledge ADR 0003 notes the new presentation.
- Existing ledgers (`memory uses`, `.agents/sessions.md`, `journal events.tsv`) are untouched and
  keep their exact lowercase headers, schemas and writers; `memory search`'s `[kinds]` line,
  `memory` pending notes, `handbook routes`/`list`, `library list`/`search` and all help output
  are untouched.
- A reader who wants a record's detail still opens the record. No new state, verified or citation
  count appears in the memory tables; the knowledge catalog gains no new column. The handbook
  `routes.md` gains one path column.
- Any future view change has a documented home and a small checklist instead of a new
  one-off layout.

## Revisit when

- a record inventory view needs a new column, a computed column, truncation or sorting by a
  displayed column; that is a data/view decision, not a formatting tweak;
- a Family B summary list stops being prose (short, structured facts), or the knowledge catalog
  gains a second long-summary list that would be better served by a shared rule;
- a Family C ledger needs a schema change, or a new append-only ledger is proposed;
- a Family D checklist or Family E command output gains structured fields that justify a table,
  or generated views become interactive rather than Markdown;
- a second table helper or a second escaping convention appears in either template.
