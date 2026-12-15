# memory — tool, optional portable semantic memory

Memory owns `.agents/memory/`: entries, the citation ledger, and the generated index and retired
views. It is an optional single-protocol tool, gated by `[tools.memory].enabled`; when disabled the
kernel does not discover it.

The protocol manifest is [protocol.toml](protocol.toml), its companion matrix is
[stm.md](stm.md), and the general contract is
[`docs/reference/memory-protocol.md`](../../docs/reference/memory-protocol.md). Kinds and sources
are registered adapter contracts, not protocols.

## Shape

```text
tools/memory/
  tool.toml           protocol = "protocol.toml"; engine commands
  protocol.toml       memory-entry protocol: states, fields, views, commands, contracts
  stm.md              lifecycle matrix (memory-entry)
  memory.py           fixed engine: protocol, kind/source registries, commands, check
  memory_entry.py     fields, structured body, lifecycle, validation
  memory_views.py     index, retired, search, citations
  README.md
  kinds/<kind>/
    kind.toml         kind contract: sections, evidence_sections
    adapter.py        validate(entry, engine)
    README.md         kind policy, template, evidence rules
  sources/<source>/source.toml
```

The engine is fixed; kinds own the content sections, sources own the evidence shape. A kind or
source variant that does not satisfy its contract is a load-time failure: only compliant adapters
register.

## Commands

Engine commands (`tool.toml`):

```text
memory list [--retired]
memory index
memory check [--all]
memory sources
memory search <word>...
```

Protocol commands (`protocol.toml`):

```text
memory use <entry> --decision ... --evidence ...
memory verify <entry>
memory reverify <entry>
memory revise <entry>
memory retire <entry> --reason ...
memory revive <entry>
```

- `list` reads the generated view; `index` regenerates both views.
- `sources` prints the generated source selection tree.
- `use` appends a citation to a verified active entry; the session must resolve through the session
  ledger.
- verify/reverify/revise/retire/revive change lifecycle status; mutating commands regenerate the
  views. The lifecycle is owned by [stm.md](stm.md).
- `search` searches names, triggers and bodies of all entries; retired results are marked.
- `memory check` reports problems, never-cited verified entries, and what `HIST` could not verify.

## Entry format

Each entry is `entries/<kebab-name>.md`. The YAML frontmatter keeps exactly the eight fields
`kinds`, `status`, `source`, `triggers`, `verified_on`, `verified_by`, `retired_on` and
`retired_reason`; it did not change.

The body is:

```markdown
# <claim> — YYYY-MM-DD

**Prevents:** the wrong decision this entry stops.

## <primary kind section 1>
...
## <primary kind section n>
...

**Former claim:** the belief this entry replaced.   (optional; required by revise)
```

- `Prevents` is a record-level line after the H1; it is the write gate.
- The H2 sections are exactly the primary kind's declared `sections`, in order, all required and
  non-empty. There are no optional content sections.
- `Former claim` is an optional record-level line after the sections; `memory revise` requires it.
- Evidence is not a section. The primary kind declares `evidence_sections`; the source's
  `evidence_checks` run on those sections only. Reviewers re-run the proof there.
- Related entries are inline relative Markdown links in the kind sections; `memory check` validates
  their targets. There is no separate `Related` section.
- Reserved section names are `Prevents`, `Former claim`, `Evidence` and `Related`.
- H3 headings are allowed inside sections; tables and code blocks are allowed. Body prose is
  English; trigger words and verbatim evidence keep their source language.

The four registered kinds:

| Kind | Sections | Evidence sections |
|---|---|---|
| warning | When it applies / Symptoms / Mechanism / What to do | Symptoms, Mechanism, What to do |
| concept | Mechanism / Examples / Failure modes / Limits | Examples, Failure modes |
| precedent | Context / Options / Decision / Consequences / Revisit when | Context, Consequences |
| preference | Rule / Scope / Why / Exceptions | Why |

`kinds` is ordered: the first kind is primary and owns the body; later kinds are tags. Each kind's
policy and template live in `kinds/<kind>/README.md`. The authoring reference is
`.agents/skills/memory-lifecycle/references/entry.md`.

The older single-line `Prevents/When/Why/Do` + `Evidence:` body is no longer accepted; migrate an
entry by moving its four answers into the primary kind's sections and its evidence into the
evidence sections.

## Kind contract

`kinds/<kind>/kind.toml`:

```toml
schema = 2
surface = "memory"
surface_api = 1
kind_contract = 1
kind = "warning"
tag = "warning"
order = 10
summary = "A silent failure and how to recognize it."
description = "A failure mode with observable symptoms, a specific response and proof."
use_when = "A failure can be recognized before it causes the wrong decision."
entry = "adapter.py"

sections = ["When it applies", "Symptoms", "Mechanism", "What to do"]
evidence_sections = ["Symptoms", "Mechanism", "What to do"]
```

A kind registers only when: its manifest is valid; `sections` are non-empty, unique and free of
reserved names; `evidence_sections` is a non-empty subset; `adapter.py` exists and exposes
`validate(entry, engine)`; `README.md` exists; order and tag are unique. Kinds are the content
axis; a kind with its own lifecycle would be a protocol, not a kind.

## Source contract

`sources/<source>/source.toml`:

```toml
schema = 2
surface = "memory"
surface_api = 1
source_contract = 1
source = "repo"
order = 30
when = "it is a committed artifact in a repository"
summary = "A repository artifact anchored to a commit."
description = "..."
evidence_checks = [
  { name = "path", pattern = 'path:[^\s]+', message = "repo evidence needs path:..." },
]
```

- Only compliant sources register: valid manifest/contract, unique order, when/summary/description,
  compilable `evidence_checks`; an optional `adapter.py` exposes `validate(entry, engine)`.
- `evidence_checks` run on the primary kind's evidence sections; check does not execute commands or
  fetch URLs.
- A source exists only if it has its own re-verification protocol. `native` is not a source:
  import must map back to user / agent / repo / doc / web.

## Checks

`python tools/tools.py memory check` validates the protocol, kinds, sources, entries, kind/source
contracts, lifecycle fields, review due dates, source evidence patterns, inline links, sessions and
the generated views. Rule families follow the workspace invariant convention; check cites the
family and number. The tool declares `protocol = "protocol.toml"`, so the repository
`PROTO-*`/`STM-*` gates also cover the protocol/STM pair.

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
- Size is a safety bound, not a routing rule: a detailed warning or precedent uses the budget; a
  longer artifact belongs in docs or a skill because its ownership differs.
