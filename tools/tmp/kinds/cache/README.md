# cache — policy

A cache entry is one tool's regenerable output: caches, probes, logs and temporary data. It is
tool-owned, safe to delete, and not a scratch entry: no ID, no NOTE, no INDEX row.

## Identity

- Directory name = tool or owner key, lowercase kebab (`host`, `pytest`, `coverage`).
- One output directory per owner key: `tmp/cache/<tool>/`.
- Nested content belongs to the tool.
- A transient probe lives under the tool's directory and is removed by the tool. An empty
  directory is acceptable; a leftover probe is a problem and `tmp cache clean <tool>` removes it.

## Commands

```text
tmp cache clean <tool>
tmp cache clean --all
```

`clean` deletes one tool's cache or all caches. No preview flag: the tool name or `--all`
is the confirmation, and the cache is rebuildable.

## Rules

- Tool caches and transient output live only under `tmp/cache/`; a cache directory anywhere else
  is a check failure.
- Python bytecode is never written; tools default to no cache and opt in to `tmp/cache/<tool>/`.
- Deleting a cache changes speed, never meaning; transient output is disposable by definition.
