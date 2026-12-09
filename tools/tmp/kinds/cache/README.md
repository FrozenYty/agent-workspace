# cache — policy

A cache entry is the retained output of one tool: regenerable, tool-owned, and safe to
delete. It is not a scratch entry: no ID, no NOTE, no INDEX row.

## Identity

- Directory name = tool name, lowercase kebab.
- One cache per tool: `tmp/cache/<tool>/`.
- Nested content belongs to the tool.

## Commands

```text
tmp cache clean <tool>
tmp cache clean --all
```

`clean` deletes one tool's cache or all caches. No preview flag: the tool name or `--all`
is the confirmation, and the cache is rebuildable.

## Rules

- Caches live only under `tmp/cache/`; a cache directory anywhere else is a check failure.
- Python bytecode is never written; other tools default to no cache and opt in to
  `tmp/cache/<tool>/`.
- Deleting a cache changes speed, never meaning.
