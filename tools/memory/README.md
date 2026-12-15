# memory — tool, optional portable semantic memory

Memory owns `.agents/memory/`: entries, the citation ledger, and the generated index and retired
views. It is an optional tool, gated by `[tools.memory].enabled`; when disabled the kernel does not
discover it.

## Shape

```text
tools/memory/
  tool.toml
  memory.py        fixed engine: discovery, commands, check orchestration
  memory_entry.py   fields, body, lifecycle, validation
  memory_views.py   index, retired, search, citation counts
  README.md
  kinds/<kind>/kind.toml
  sources/<source>/source.toml
```

The engine is fixed; kinds are the content axis, sources are the evidence axis. Both are
discovered from manifests and may add an optional `adapter.py` (`validate`). Adding a kind or
source does not change the engine.

## Commands

```text
memory list [--retired]
memory index
memory check [--all]
memory sources
memory search <word>...
memory use <entry> --decision ... --evidence ...
memory verify <entry>
memory reverify <entry>
memory revise <entry>
memory retire <entry> --reason ...
memory revive <entry>
```

- `list` reads the generated view; `index` regenerates both views.
- `sources` prints the generated source selection tree.
- `use` appends a citation to a verified active entry.
- verify/reverify/revise/retire/revive change lifecycle status; mutating commands regenerate
  the views.
- `search` searches names, triggers and bodies of all entries; retired results are marked.

## Entry format

Each entry is `entries/<kebab-name>.md`. The YAML frontmatter carries `kinds`, `status`, `source`,
`triggers`, `verified_on`, `verified_by`, `retired_on` and `retired_reason`. The body is an H1
`# <claim> — YYYY-MM-DD`, followed by four list items for `Prevents`, `When`, `Why` and `Do`, an
optional `Former claim` item, and the `**Evidence:**` line last. The earlier plain-label shape
(`**Prevents:**` lines without list markers and `Evidence: ...` without bold) stays accepted.
The authoring reference is `.agents/skills/memory-lifecycle/references/entry.md`; field and
evidence rules live in `memory_entry.py` and the source adapters.

## Adapters

`kinds/<kind>/kind.toml`:

```toml
schema = 1
kind = "warning"
tag = "warning"
order = 10
summary = "A silent failure and how to recognize it."
```

`sources/<source>/source.toml`:

```toml
schema = 1
source = "web"
order = 50
when = "it is a live page"
summary = "..."
evidence_checks = [
  { name = "url", pattern = 'https?://\S+', message = "..." },
]
```

- The generated source tree is ordered by `order`; `when` is the selection prompt.
- `evidence_checks` validate the single Evidence line; check does not execute commands or
  fetch URLs.
- A source exists only if it has its own re-verification protocol. `native` is not a source:
  import must map back to user / agent / repo / doc / web.

## Configuration

```toml
[tools.memory]
enabled = false
review_days = 30
max_entry_bytes = 8192
```

- When enabled, `memory index` creates the area, the generated views and the empty citation
  ledger; entries are then authored under `.agents/memory/entries/`.
- The public mold ships with `memory = false`; a specialization enables it and creates its own
  entries.
