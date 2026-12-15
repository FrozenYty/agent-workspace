# handbook — tool, self-registering local knowledge

Handbook owns `.agents/handbook/`: user-owned pages, optional files, the generated catalog and the
generated active-key registry. It is optional and gated by `[tools.handbook].enabled`; when disabled
the kernel discovers no commands. A tool that was never enabled has no area; disabling after use
leaves authored pages and files in place (see [Enablement](#enablement)).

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

## Enablement

See the [optional-tool policy](../../docs/reference/optional-tools.md).

### Effects

- Adds the `handbook` commands and the owner of `.agents/handbook/`.
- `handbook index` creates the area, `index.md` and `routes.md`; before that command the area is
  absent.
- Pages and their files are authored data. Enabling creates no authored pages or user files;
  `handbook index` creates only the generated catalog and routes.
- Disabling removes the commands but leaves authored pages and files in place; the generated
  catalog and routes are ignored while disabled. No state protocol is registered and no other
  tool's records change.

### Enable

After the owner explicitly chooses to enable it, set:

```toml
[tools.handbook]
enabled = true
```

Then run:

```text
python tools/tools.py handbook index
python tools/tools.py handbook check
python tools/tools.py check
```

Enabling does not author a page or create user files.

### Verify

- `python tools/tools.py spec` lists the handbook commands.
- `python tools/tools.py handbook list` succeeds with an empty active-key registry.
- `.agents/handbook/index.md` and `.agents/handbook/routes.md` exist.
- `python tools/tools.py handbook check` and `python tools/tools.py check` exit 0.
- A failure signal is a missing generated view, a check problem, or handbook still absent from
  `spec` after the config edit.

### Disable and roll back

After the owner chooses to disable it, set:

```toml
[tools.handbook]
enabled = false
```

Then run `python tools/tools.py check`. The kernel stops discovering the commands; authored pages,
user files and generated views remain on disk and are ignored. Remove the area only if the owner
deliberately chooses to discard those files; nothing deletes it automatically. Re-enabling follows
the **Enable** steps again.
