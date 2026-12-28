# Generated view formats

This page is the normative presentation contract for generated Markdown views in this template
and its sibling knowledge template. It decides which views are Markdown tables, the columns and
cell rules those tables use, and what an empty view looks like. Owner READMEs own which command
writes a view, its records, ordering, section order and counts; the
[state protocol](state-protocol.md), [memory protocol](memory-protocol.md) and each tool's
README own the content. The decision is
[ADR 0051](../decisions/0051-generated-record-views-are-tables.md).

These rules are presentation only. A view is still a projection: no record field, event, journal
row, config value, command name, ordering rule, section order or count changes with a view
format, and a format change needs no data migration. A generated view is read, not edited; run
the owning command (`state fold`, `identity fold`, `memory index`, `handbook index`, `tmp index`,
or `library index` on knowledge).

## View families

Every generated view belongs to exactly one family. The family decides whether the view is a
table; the view-specific table below decides its exact columns and empty state.

| Family | Shape | Rule |
|---|---|---|
| A — record inventory / index | Markdown table | One table per existing section, one row per item. Exact columns are listed below. No header-only table. Used for every record inventory and index view. |
| B — narrative catalog list | Markdown list | Linked title, summary and date keep their list form. The summary is the catalog gist; a table would truncate it or turn a paragraph into a cell. Only the knowledge `contents` and topic views are in this family. |
| C — stable append-only ledger | existing table or TSV | Exact existing lowercase headers and schema stay unchanged. Rows are appended by the owning command, never re-rendered through the inventory table grammar. |
| D — working checklist | Markdown task list | `[ ]` / `[x]` rows owned by a session. Never a table. Only the memory recall checklist is in this family. |
| E — instruction / command view | blocks or aligned text | `startup`, `finish`, command output (`handbook routes`, `handbook list`, `tmp list`, `memory sources`, `memory search`, `library list`, `library search`), help and `--help` keep their own block or aligned layout. Not generated files. |
| F — machine view | JSON or cache | `spec` JSON, `search --json` where offered, and tool caches are machine surfaces, not Markdown tables. |

### View inventory

| Template | View | Family |
|---|---|---|
| workspace | `.agents/state/current.md`, `.agents/state/history.md` | A — record inventory |
| workspace | `.agents/identity/current.md`, `.agents/identity/history.md` | A — record inventory |
| workspace | `.agents/memory/index.md`, `.agents/memory/retired.md` | A — record inventory |
| workspace | `.agents/handbook/index.md`, `.agents/handbook/routes.md` | A — record inventory |
| workspace | `tmp/index.md` | A — record inventory |
| workspace | `.agents/memory/uses.md`, `.agents/sessions.md` | C — stable ledger |
| workspace | `.agents/memory/recalls/<session>.md` | D — working checklist |
| workspace | `startup`, `finish`, `handbook routes`, `handbook list`, `tmp list`, `memory search`, `memory sources`, `identity list`, help | E — instruction / command view |
| workspace | `spec` JSON, caches under `tmp/cache/` | F — machine view |
| knowledge | `vault/library/catalog/index.md`, `vault/library/catalog/terms.md` | A — record inventory |
| knowledge | `vault/library/catalog/contents.md`, `vault/library/catalog/topics/<topic>.md` | B — narrative catalog list |
| knowledge | `tmp/index.md` | A — record inventory |
| knowledge | `vault/library/journal/events.tsv` | C — stable ledger |
| knowledge | `startup`, `finish`, `library list`, `library search`, `figures list`, `tmp list`, help | E — instruction / command view |
| knowledge | `spec` JSON, `library search --json`, caches under `tmp/cache/` | F — machine view |

`state read`, `identity read` and `memory list` print the generated Family A view unchanged;
they add no second format.

## Table grammar

A Family A table is a Markdown table with:

- a header row, a separator row of `---` cells matching the column count, then one row per
  item, in the view's existing order;
- one table per existing section, under the existing section heading. Section order, item order
  and count lines stay exactly as they were; a table never adds a new section, sort or total;
- the exact columns listed in [Exact tables](#exact-tables) for that view. No new record field is
  added by a view: records keep the fields they already had. The one added presentation field is
  the handbook routes `Page` column defined below. `## Counts` and `## State` summary bullets
  remain bullets, never tables;
- cells rendered by the shared helpers in `tools/lib.py`, in both templates. `lib.table_row(*cells)`
  renders one row. `lib.table_cell(value)` is the plain-text cell rule: it collapses every
  whitespace run (including newlines and tabs) to one space, trims the ends, escapes a raw `\`
  as `\\` and then a `|` as `\|`, and never truncates. A raw `\|` in input therefore becomes
  `\\\|` (three backslashes before the pipe), so the backslash stays literal text and GFM still
  sees one cell. Cells that carry preformatted inline Markdown — the knowledge `Title` link,
  `Topic` link, bold `Alias` and joined entry links in `terms.md` — are wrapped in
  `lib.table_markup(value)`; `table_cell` keeps their inline Markdown and its link/bold escapes
  and applies only whitespace collapse and `|` → `\|` to them before `table_row` joins the row.
  Every cell is therefore one line, and one record is one row. Text is not shortened: open the
  record or page when the cell is not enough.

Cell conventions inside the tables:

- **IDs, keys, entry names, lease IDs and session IDs** are inline code. This covers state and
  identity IDs, handbook page IDs and keys, memory entry names, tmp IDs, knowledge entry IDs and
  `tmp` IDs. The handbook `Page` path is code too.
- **Human titles** stay plain text or the link the view already used. State titles, identity
  personas, handbook titles and triggers, and tmp titles are plain `table_cell` text. Knowledge
  catalog `Title` and `Topic` links, the bold `Alias` and the joined entry links in `terms.md`
  are preformatted Markdown cells: the view escapes its link labels first, wraps the cell in
  `lib.table_markup(...)`, and `table_cell` then applies only whitespace and pipe escaping. That
  keeps link brackets and backslashes intact instead of double-escaping them as plain text.
- **Timestamps** are full RFC 3339 with seconds and the host offset, rendered by
  `lib.view_stamp` or `lib.view_id_stamp` as the view already did. No short date is introduced in
  a table. The memory `Retired on` column keeps its stored `retired_on` date value, and the
  knowledge `Updated` column keeps its `view_stamp` value.
- Counts are numbers; everything else stays plain text unless the list above says code or link.

## Exact tables

### Workspace

- **`.agents/state/current.md`** — generated header unchanged. Each nonempty protocol section
  (alphabetical) gets `| Status | ID | Title | Time |` and a `|---|---|---|---|` separator. Rows:
  status plain, ID code, title plain, full view timestamp. A section with no rows is omitted; if
  no rows exist there is no table. `## Counts` bullets and its section order are unchanged.
- **`.agents/state/history.md`** — same as current, with `| Status | ID | Title | Resolved |`
  as the table header. Header, window line and `## Counts` are unchanged. A history row's
  `Resolved` value is the terminal time at full RFC 3339.
- **`.agents/identity/current.md`** — when active leases exist, `## Active leases` carries
  `| Identity | Persona | Session | Since |`. Rows: identity code, persona plain, session code,
  full timestamp. With no active leases the section is omitted and no table exists. `## Counts`
  bullets are unchanged.
- **`.agents/identity/history.md`** — when visible transfers exist, `## Leases` carries
  `| Type | Lease | Identity | From → To | At |`. Rows: type plain (`assume`, `release`,
  `takeover`, …), lease ID code, persona plain, transition, full timestamp. A transition joins
  the two endpoints with ` → `: each session endpoint is in backticks, while `dormant` and `?`
  stay plain. With no visible transfers the section is omitted and no table exists. Header,
  window line and `## Counts` are unchanged.
- **`.agents/memory/index.md`** — generated header and kind legend unchanged. When active
  entries exist, `| Entry | Kinds |`; rows: entry name code, kinds plain and comma-separated in
  kind order (for example `warning, concept`). With no active entries no table is written
  (header and legend only). There is deliberately no State, verified or citation-count column.
- **`.agents/memory/retired.md`** — header and legend unchanged. When retired entries exist,
  `| Entry | Kinds | Retired on |`; rows: entry name code, kinds plain, `retired_on` raw value
  (`?` when absent). With no retired entries no table is written.
- **`.agents/handbook/index.md`** — every page appears once under `## Active` or `## Archived`.
  Each nonempty status section is `| ID | Title |` with the ID in code and the title as
  `table_cell` renders it. An empty status section is `- none yet` instead of a header-only
  table. The generated note reads `do not edit.`
- **`.agents/handbook/routes.md`** — generated note `do not edit.`; one row per active keyed
  page sorted by key: `| Key | ID | Page | Reach for it when... |`. Key and ID are code; `Page`
  is the code-formatted repo-relative path `.agents/handbook/entries/<page_id>/page.md`; the
  trigger text is escaped and never truncated. With no active keyed pages the preamble stays,
  no table header is emitted, and the body is `- none yet`. The
  [command output is separate](#handbook-routes-is-a-view-and-a-command).
- **`tmp/index.md`** — `| ID | Kind | Created | Title |`; ID code, kind plain, `Created` full
  timestamp rendered from the ID, title escaped. Newest first is unchanged. With no indexed
  entries the body is `- none yet` instead of a header-only table.
- **Ledgers and TSV (Family C, unchanged):** `.agents/memory/uses.md`
  (`date | entry | session | decision | evidence`), `.agents/sessions.md`
  (`session | first_seen`) and knowledge's `vault/library/journal/events.tsv` keep their exact
  existing lowercase headers, schema and writers. They are not table inventory views, use no
  `table_row`, and are not migrated to the table grammar above.

### Knowledge

- **`vault/library/catalog/index.md`** — generated header, intro links and `## State` count
  bullets (`verified`, `drafted`, `retired`) unchanged. `## Verified` is
  `| ID | Title | Verified |` for up to eight recent verified entries: ID code, linked title
  (`table_markup` cell), full verified timestamp. `## Drafts` is `| ID | Title | Updated |` for
  up to eight newest drafts: ID code, linked title (`table_markup` cell), full updated
  timestamp. `## Topics` is `| Topic | Verified entries |`: topic link (`table_markup` cell),
  count. A section with no rows keeps `- none yet` and writes no table.
- **`vault/library/catalog/terms.md`** — `## Aliases` is `| Alias | Verified entries |`:
  alias bold and link-text escaped (`table_markup` cell), verified entry links joined by ` · `
  (`table_markup` cell). With no aliases the body is `- none yet`.
- **`vault/library/catalog/contents.md`** and **`vault/library/catalog/topics/<topic>.md`** —
  unchanged narrative lists (Family B): each entry is a linked title, its summary and its date
  (plus the existing `changed since verified` mark). These views are the deliberate exception to
  the table rule: the long summary is the catalog's gist for a reader scanning chapters, and a
  table would either truncate it or make prose a cell. They are not converted to tables.
- **`tmp/index.md`** (knowledge) — `| ID | Kind | Created | Title |`; ID code, kind plain,
  `Created` full timestamp rendered from the ID, title escaped by the shared helper. Newest first
  is unchanged. With no indexed entries the body is `- none yet` instead of a header-only table.

### Empty states

| View | Empty section or view |
|---|---|
| workspace `state/current.md`, `state/history.md` | omit the section; no table when no rows |
| workspace `identity/current.md`, `identity/history.md` | omit `## Active leases` / `## Leases`; no table |
| workspace `memory/index.md`, `memory/retired.md` | no table; generated header and legend only |
| workspace `handbook/index.md` | `- none yet` under an empty `## Active` / `## Archived` |
| workspace `handbook/routes.md` | `- none yet` after the preamble; no table header |
| workspace `tmp/index.md` | `- none yet` |
| knowledge `catalog/index.md` | `- none yet` under an empty `Verified` / `Drafts` / `Topics` |
| knowledge `catalog/terms.md` | `- none yet` under `## Aliases` |
| knowledge `tmp/index.md` | `- none yet` |

A Family A record-inventory table that is header-only or separator-only is never a valid view.
Family C stable ledgers keep their own append contract: workspace `memory/uses.md` is created as
a header-only Markdown table and may remain rowless.

## `handbook routes` is a view and a command

`.agents/handbook/routes.md` is the generated Family A view, written by `handbook index`, with
the `Page` column described above. Its `Page` value is the same repo-relative
`.agents/handbook/entries/<page_id>/page.md` path the command prints, in a code-formatted cell.

`python tools/tools.py handbook routes` (startup step 20) is a distinct Family E command
output and remains unchanged: for each active keyed page it prints the `key  page_id  page_path`
line, then `  when: <trigger>`, and ends with `routes: N`; an empty handbook prints `routes: 0`.
It reads live pages, writes nothing and is the copyable read interface; it does not print a
table, a `Page` column or a Markdown header. Both surfaces derive from the same active keyed
pages: a change to route data or presentation updates `handbook_routes.py` (and the generated
view check), `handbook index`, the owner README and exact-output tests together.

## Shared helper and changing a view

`lib.table_cell(value)`, `lib.table_markup(value)` and `lib.table_row(*cells)` in `tools/lib.py`
are the one table implementation for both templates' touched table renderers. `table_cell` owns
the plain-text rule (whitespace collapsed, raw backslashes then pipes escaped, no truncation);
`table_markup` marks preformatted inline Markdown so its link and bold escapes survive and only
whitespace collapse and pipe escaping are added; `table_row` renders the row. Knowledge library
title, topic and alias/link cells use `table_markup`; the other touched cells are plain
`table_cell` text. New or changed inventory tables use these helpers instead of local escaping;
that is what closes the previous per-view escaping gaps (workspace `tmp` newlines and pipes,
handbook pipes and whitespace, knowledge titles and links). The stable ledger writers keep their
own append contracts and are exempt.

A view change is render-only. When changing a view's columns, empty text, generated note or cell
handling, update in the same change:

1. the renderer that writes the view (and the shared helper only when the grammar itself
   changes);
2. this reference, the owner README and any protocol README that shows the view;
3. the exact-output tests and, where a view has a check, the generated-view comparison;
4. any migration note in [apply a template update](../how-to/apply-template-update.md).

Changing which fields a record carries or which events exist is a protocol/schema decision, not
a view change; it needs its own ADR and migration. A presentation change never edits records and
never requires a data migration. New views pick a family here: a record inventory or index is a
Family A table; only a narrative catalog with long summaries may stay a list under Family B and
must be named above; checklists, command output and instruction views stay blocks; machine views
stay JSON, TSV or caches.

## Revisit when

- a record view needs a new column, a computed column, truncation, or sorting by a displayed
  column rather than its existing view order;
- a Family B summary list becomes short, structured facts that a table reads better than prose,
  or the summary stops being the catalog gist;
- a Family C ledger needs a schema change (a new ADR and migration), or a new append-only ledger
  is proposed (it should name its exact lowercase headers here and in its owner README);
- a Family D checklist or Family E command output gains structured fields that would justify a
  table, or generated views become interactive rather than Markdown.
