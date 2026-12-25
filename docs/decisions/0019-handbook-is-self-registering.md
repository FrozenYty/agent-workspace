# 0019 — Handbook is a self-registering local knowledge tool

- **Status:** Superseded
- **Date:** 2026-12-12
- **Supersedes:** —
- **Superseded by:** 0026, 0043

## Context

The workspace has design facts under `docs/`, evidence-backed lessons in memory, methods in skills, current
work in state, and disposable work in tmp. It has no home for stable, user-owned local facts, policies and files
that are needed at a particular moment. The old reference tool solved that with a trigger key and a stable page ID,
but its five-line page header and central route table duplicated responsibilities.

The handbook must not become a second docs tree, a scratch area, or a memory clone. It also must not use directory
location for category or state, because moving a page breaks links and user files.

## Decision

`handbook` is an optional tool at `.agents/handbook/` with a single `entries/` directory:

```text
.agents/handbook/
├── index.md      generated catalog
├── routes.md     generated active-key registry
└── entries/
    └── HBK.../
        ├── page.md
        └── <user files>
```

A page is a directory named by the shared `lib.new_id` generator with the registered `HBK` prefix. The page body
is `page.md` with exactly one H1; it may contain arbitrary user files in the same directory.

Frontmatter carries only the state a page must declare:

```yaml
---
status: active | archived
key: <lowercase-hyphen key, optional>
when: <one sentence, required with key>
---
```

- ID comes from the directory name.
- Key and when come from the page that registers itself.
- Title comes from the H1.
- User files live beside `page.md`.

`routes.md` is generated from active pages that declare a key. `index.md` is generated from every page and is
split into Active and Archived sections. The root `AGENTS.md` contains one pointer to the handbook; it does not
contain a route table.

Archive and restore change only `status`. The page and its files never move. An archived page keeps its key, but
`routes.md` excludes it; restoring re-registers it when key and when are present. `stm.md` records the
active/archive transition.

The tool uses `stm = "stm.md"` and is optional (`enabled = false` by default). Its helpers are split by format:
`handbook_page.py` owns page frontmatter and files, `handbook_routes.py` owns the registry view,
`handbook_index.py` owns the catalog view, and `handbook.py` owns command orchestration.

## Rationale

- A page that owns its key is a self-registering entry, not a central assignment.
- A stable ID and fixed path keep links and user files valid across archive and restore.
- `index.md` and `routes.md` answer different questions: catalog vs current registry.
- The frontmatter `status` matches the state/memory convention and removes directory state.
- The pointer in `AGENTS.md` stays stable; adding a page or key does not edit the contract.
- An optional tool keeps the generic template free of local machine facts.

## Consequences

- A route key is unique across active and archived pages; an archived page reserves its key.
- `handbook check` validates status, key/when pairing, key uniqueness, H1, generated views and relative links.
- Restoring a keyed page restores its route; restoring an unkeyed page only returns it to the catalog.
- Moving user files is never necessary for state; only explicit user edits move them.
- The old reference pages are a source of content, not a format to copy.

## Revisit when

- a page needs more than active/archived, or a page needs multiple keys;
- the handbook needs a second user-owned directory;
- the route view becomes large enough that a different discovery path is needed.
