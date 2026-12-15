# handbook — tool, self-registering local knowledge

Handbook owns `.agents/handbook/`: user-owned pages, optional files, the generated catalog and the
generated active-key registry. It is optional and gated by `[tools.handbook].enabled`; when disabled
the kernel discovers no commands and the area does not exist.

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

## Commands

```text
handbook list
handbook check
handbook index
handbook new --title ... [--key ... --when ...]
handbook archive <ID>
handbook restore <ID>
```

- `index` creates the area and regenerates `index.md` and `routes.md`.
- `new` writes a page with `status: active`; with a key, it registers in `routes.md`.
- `archive` changes only `status`; the page and user files stay in place and leave the route view.
- `restore` changes only `status`; a page with key and when registers again.

## Check

`handbook check` validates page IDs, frontmatter fields, H1, key uniqueness, relative links, the root
layout, the generated catalog and the generated routes. It does not judge page content, language or
user file types.

## State

[protocol.toml](protocol.toml) is the `handbook-page` protocol manifest: it declares the page
fields, states, commands and views. [stm.md](stm.md) is its companion matrix and owns the small
`active` ↔ `archived` transition; `tool.toml` declares `protocol = "protocol.toml"`. There is no
review clock, evidence field, candidate state or automatic expiry. `new`, `archive` and `restore`
are protocol commands; `list`, `check` and `index` are engine commands.
