# handbook — required local facts, policies and files

Handbook owns `.agents/handbook/`: owner-authored pages, optional files, the generated catalog and
the generated active-key registry. It is a **required** tool. The kernel always discovers its
commands, protocol and check; there is no enablement switch, no disable step and no place in the
optional setup offers.

Required means available, not populated. The template ships no handbook area, no sample page and
no user content. An absent area or a handbook with zero pages is a valid empty state. Content is
owner-authored: setup, template updates and `handbook index` never create a page, and the tool
never invents a fact or copies one from another area. See [ADR 0043](../../docs/decisions/0043-handbook-is-required-and-its-routes-are-read-before-work.md).

## Start

`handbook routes` is startup step 20: run `python tools/tools.py handbook routes` at Start.
It prints each active keyed route as `key  page_id  repo-relative page path`, then the next
line `  when: <trigger>`, and ends with `routes: N`; an empty handbook prints `routes: 0`.
Read the list and open each active page whose `when` applies to the work you are about to do,
before acting. An absent or empty result means no local policy is registered; it does not mean
the handbook is optional. Do not author a page merely to satisfy the read; handbook content is
owner-authored.

`routes` is read-only, takes no arguments and validates pages while it reads live data; it does
not write `routes.md`. A failed validation prints the findings on stdout and ends with
`handbook routes: N problem(s); nothing listed` (exit 1); regenerate stale views with
`handbook index` when pages are valid. `routes.md` remains the generated view; `handbook routes`
is the startup read contract and a distinct copyable interface. The generated table adds a `Page`
path column; the command output does not (see [Generated views](#generated-views)). A failed
startup step is reported to the owner and followed in
this README; do not skip it or claim success. Handbook declares no `finish_order` and has no
finish step: `handbook check` runs through aggregate `check` at finish step 10, while `list` is
a read convenience and `index`, `new`, `archive` and `restore` are task or administrative
mutations. See the [Start and finish lifecycle](../../docs/reference/lifecycle.md).

## Shape

```text
.agents/handbook/
  index.md          generated table catalog, Active and Archived
  routes.md         generated table of active keyed pages (Key, ID, Page, trigger)
  entries/
    HBK.../
      page.md       frontmatter status/key/when, one H1, body
      <user files>
```

A page is a directory named by the shared `lib.new_id` generator with the `HBK` prefix. The directory
is the page ID; the H1 is the title; the page itself declares its optional key and when.

```markdown
---
status: active
key: git
when: Before changing git state.
---

# Git in this workspace
```

`status` is required and is `active` or `archived`. `key` and `when` are either both absent or both
present. No other frontmatter fields are allowed. `page.md` has exactly one H1. Other files in the
page directory belong to the user.

Generated handbook files and frontmatter are English. User documents in a page directory may keep
their own language.

## What belongs here

Handbook is the durable, owner-owned home for **current local facts, policies and files** that an
agent should consult at a particular moment. Typical pages are the machine environment and runtime
ownership, how to work with the owner, and local git rules; a page may carry the reference files it
links.

It is not a generic bucket. The boundary with its neighbours is:

| Material | Owner |
|---|---|
| Durable local facts, policies and owner reference files | handbook |
| Current task truth, assignments and handoffs | state |
| Agent scratch, downloads, experiments, drafts and temporary probes | `tmp/scratch` |
| Regenerable caches, probes, logs and temporary tool data | `tmp/cache/<tool>/` |
| Repository design, contracts and instructions that belong to the template | `docs/` |
| Evidence-backed reusable claims with review and citations | memory |
| Harness-owned runtime temp (snapshots, spill files, sandbox temp) | outside the workspace; never handbook or `tmp/` |

A scratch entry can be **promoted** only by deliberately authoring or updating a handbook page with
the durable part of what was learned, then discarding the scratch when its NOTE says so. Copying a
scratch directory into the area, or keeping a scratch alive as a de facto knowledge store, is not
promotion. An archived page is still durable; archive only hides it from the active routes and moves
it under Archived in the catalog.

## Empty state and the read contract

- An absent `.agents/handbook/` directory, or an indexed handbook with zero pages, is valid.
  `handbook list` and `handbook routes` print `routes: 0`; `handbook check` and aggregate `check`
  exit 0.
- `handbook index` creates the area and writes `index.md` and `routes.md`; it creates no page.
  `handbook new` creates the first page, its directory and the generated views.
- Once `.agents/handbook/` exists, its generated views must exist and match the pages; see
  [Check](#check).
- At session start, `python tools/tools.py startup` includes the `handbook routes` step (order
  20, after `state read`). Run it and open only the active pages whose `when` matches the work
  about to be done; each row carries the key, page ID, page path and trigger. An absent or empty
  registry means no local policy is registered, not that the handbook is optional.
- `index.md` and `routes.md` are generated views: read them, never hand-edit them. Run
  `handbook index` or the owning command after changing pages. Their generated note reads
  `do not edit.`

## Generated views

Both views are Markdown tables built with the shared plain-text `lib.table_row`/`lib.table_cell`
helper: cells are one line, whitespace is collapsed, raw backslashes then pipes are escaped, and
nothing is truncated; see [view-format](../../docs/reference/view-format.md) and
[ADR 0051](../../docs/decisions/0051-generated-record-views-are-tables.md).

- `index.md` — every page once under `## Active` or `## Archived`, each a `| ID | Title |` table
  with the ID in backticks and the title plain. An empty status section is `- none yet`; no
  header-only table is written.
- `routes.md` — one row per active keyed page sorted by key:
  `| Key | ID | Page | Reach for it when... |`. Key and ID are in backticks; `Page` is the
  code-formatted repo-relative path `.agents/handbook/entries/<page_id>/page.md`; the trigger
  text is escaped and never truncated. With no active keyed pages the preamble stays, no table
  header is written and the body is `- none yet`.

The `handbook routes` command output is unchanged and is not this table: it prints each route as
a `key  page_id  page_path` line, then `  when: <trigger>`, and ends with `routes: N`
(`routes: 0` when empty). Keep the command output and the generated table in step when a route's
key, path or trigger changes.

## Commands

```text
handbook list
handbook routes
handbook check
handbook index
handbook new --title ... [--key ... --when ...]
handbook archive <ID>
handbook restore <ID>
```

- `list` prints the active key registry (`key`, `id`, `title`); use `handbook routes` for the
  page path and trigger text.
- `routes` prints the active routes and page paths described under [Start](#start); it reads live
  pages, writes nothing, and on validation failure prints the findings followed by
  `handbook routes: N problem(s); nothing listed` (exit 1).
- `index` creates the area and regenerates `index.md` and `routes.md`.
- `new` writes a page with `status: active`; with a key and when, it registers in `routes.md`.
- `archive` changes only `status`; the page and user files stay in place and leave the route view.
- `restore` changes only `status`; a page with key and when registers again.
- `new`, `archive` and `restore` print `handbook: created <repo-relative page directory>`,
  `handbook: archived <ID>` and `handbook: restored <ID>` on stdout.
- When page validation fails, `list`, `routes` and `index` print the findings on stdout and end
  with `handbook list: N problem(s); nothing listed`, `handbook routes: N problem(s); nothing
  listed` or `handbook index: N problem(s); nothing written`; all exit 1, `list` and `routes`
  print no partial table and `index` writes no view.

## Check

`handbook check` validates the area; aggregate `check` always runs it. It prints the findings and
ends with `handbook check: N problem(s)` (exit 1 when any). It never judges page content, language
or user file types.

| Family | What it proves |
|---|---|
| `ROOT-1..3` | When the area exists, its root has only `index.md`, `routes.md` and `entries/`, and the generated files are files. |
| `PAGE-0..8` | Each page package has `page.md`, a valid HBK directory, allowed frontmatter fields, valid status, key/when shape, one H1, no symlinks. |
| `KEY-1` | A route key is unique across active and archived pages; an archived page still reserves its key. |
| `LINK-1..2` | Markdown links inside a page's files stay inside the handbook and resolve. |
| `INDEX-1..2` | The generated catalog exists and matches every page, in Active and Archived. |
| `ROUTES-1..2` | The generated routes exist and match the active keyed pages and their trigger text. |

An absent area produces no problems. An existing area with missing or stale generated views fails
until the owning command regenerates them; missing `entries/` in an existing area is a root problem,
not an empty handbook. Protocol and STM pairing is checked by the shared protocol checks.

## State

[protocol.toml](protocol.toml) is the `handbook-page` protocol manifest: it declares the page
fields, states, commands and views. [stm.md](stm.md) is its companion matrix and owns the small
`active` ↔ `archived` transition; `tool.toml` declares `protocol = "protocol.toml"`. There is no
review clock, evidence field, candidate state, event history or automatic expiry. `new`, `archive`
and `restore` are protocol commands; `list`, `routes`, `check` and `index` are engine commands.

The page file is the record and git is its history. Archiving never moves a page or its files.
This is deliberately smaller than state: handbook has one owner-authored page lifecycle, not
multi-protocol current-work truth, and its quality bar is that the small lifecycle, its empty
state, its triggers and its generated views are explicit and checked.

## Changing from the optional handbook

Before ADR 0043 the tool was optional and gated by `[tools.handbook].enabled`. That switch is
retired: a required tool ignores it, `ARCH-3` refuses `enabled` under a required tool, and the setup
offers no longer include handbook. A specialization taking the change removes the legacy config
block, keeps its existing pages and files, and runs `handbook index`, `handbook check` and aggregate
`check`. The template had no handbook area, so there is no template content to copy over an
instance; the owner remains the only author of pages.
