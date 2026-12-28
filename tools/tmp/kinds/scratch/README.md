# scratch — policy

A scratch entry is a disposable work area: the agent's temporary bench, a download, an
experiment, a draft. It has an ID, a NOTE, and a place in the index; it has no lifecycle
state and can be discarded at any time.

## Identity

- Directory name = `SCR` + UTC timestamp + four Crockford characters.
- The ID is immutable and sorts chronologically.
- `tmp/scratch/new` prints the ID.

## NOTE

```markdown
# <one-line title>

**What:** <what this entry contains / what is being tried>

**Why:** <why it exists / what question it answers>

**Discard when:** <when it can be thrown away or promoted>
```

- The H1 is the INDEX title.
- The three labels are required, non-empty, in this order.
- No frontmatter, no status, no `Started` (the ID carries time).
- No `##` sections, tables or fill placeholders.

## Index

`tmp/index.md` lists every scratch entry as the table `| ID | Kind | Created | Title |`, sorted
by kind order and then newest first; the ID is in backticks and the title is escaped by the
shared `lib.table_row` helper. With no indexed entries the body is `- none yet`. The index is
generated; `tmp index` rebuilds it. See [view-format](../../../../docs/reference/view-format.md).

## Commands

```text
tmp scratch new --title ... --what ... --why ... --discard-when ...
tmp scratch discard <ID>
```

`discard` deletes one entry; there is no bulk scratch delete and no preview flag. The exact
ID is the confirmation.
