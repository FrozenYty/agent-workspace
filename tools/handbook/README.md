# handbook — required local facts, policies and files

Handbook owns `.agents/handbook/`: owner-authored pages, optional files, the generated catalog and
the generated active-key registry. It is a **required** tool. The kernel always discovers its
commands, protocol and check; there is no enablement switch, no disable step and no place in the
optional setup offers.

Required means available, not populated. The template ships no handbook area, no sample page and
no user content. An absent area or a handbook with zero pages is a valid empty state. Content is
owner-authored: setup, template updates and `handbook index` never create a page, and the tool
never invents a fact or copies one from another area. See [ADR 0043](../../docs/decisions/0043-handbook-is-required-and-its-routes-are-read-before-work.md).

## Shape

```text
.agents/handbook/
  index.md          generated catalog, Active and Archived
  routes.md         generated registry of active keyed pages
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
  `handbook list` prints `routes: 0`; `handbook check` and aggregate `check` exit 0.
- `handbook index` creates the area and writes `index.md` and `routes.md`; it creates no page.
  `handbook new` creates the first page, its directory and the generated views.
- Once `.agents/handbook/` exists, its generated views must exist and match the pages; see
  [Check](#check).
- At session start, after `state read`, the workspace contract requires reading
  `.agents/handbook/routes.md` when it exists. Open only the active pages whose `when` matches the
  work about to be done; the route row carries the key, ID and trigger. An absent or empty registry
  means no local policy is registered, not that the handbook is optional.
- `index.md` and `routes.md` are generated views: read them, never hand-edit them. Run
  `handbook index` or the owning command after changing pages.

## Commands

```text
handbook list
handbook check
handbook index
handbook new --title ... [--key ... --when ...]
handbook archive <ID>
handbook restore <ID>
```

- `list` prints the active key registry (`key`, `id`, `title`); use `routes.md` for the trigger text.
- `index` creates the area and regenerates `index.md` and `routes.md`.
- `new` writes a page with `status: active`; with a key and when, it registers in `routes.md`.
- `archive` changes only `status`; the page and user files stay in place and leave the route view.
- `restore` changes only `status`; a page with key and when registers again.
- `new`, `archive` and `restore` print `handbook: created <repo-relative page directory>`,
  `handbook: archived <ID>` and `handbook: restored <ID>` on stdout.
- When page validation fails, `list` and `index` print the findings on stdout and end with
  `handbook list: N problem(s); nothing listed` or `handbook index: N problem(s); nothing written`;
  both exit 1, `list` prints no partial table and `index` writes no view.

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
and `restore` are protocol commands; `list`, `check` and `index` are engine commands.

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
