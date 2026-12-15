# System map

This page is the stable map of the workspace: what the layers are, which tools
exist, and where each tool's own documentation lives. It does not repeat command
tables, card schemas or file trees; those belong to the owner document beside the
tool. `python tools/tools.py spec` is the machine-readable source for commands and adapters.

## Root

```text
agent-workspace/
├── AGENTS.md                the checkout-run workspace contract
├── README.md                what the workbench is and how to run it
├── config.toml              host, internal identifier, ids, tool enablement/settings
├── docs/                    explanation, reference, how-to, decisions
├── .agents/                 the agent's own areas
│   ├── sessions.md          workspace session ledger
│   ├── skills/              self-contained method packages
│   ├── state/               records of what is true now
│   └── handbook/            optional self-registering local knowledge
├── tools/                   programs, source only
│   ├── tools.py             kernel: discovery, validation, dispatch
│   ├── lib.py               shared record, ID and view helpers
│   ├── host/                base tool
│   ├── check/               aggregate check
│   ├── state/               state tool
│   ├── tmp/                 scratch and cache tool
│   ├── handbook/            optional local knowledge tool
│   ├── identity/            optional identity tool
│   └── memory/              optional memory tool
├── tests/                   reference behavior suite: unit, integration, e2e
├── pytest.ini               test configuration; caches under tmp/cache
└── tmp/                     runtime scratch, gitignored, never backed up
```

Optional areas (`.agents/handbook/`, `.agents/identity/`, `.agents/memory/`) are
created only when their tool is enabled; the public template does not seed them.

## Layers

```text
host            filesystem, clock, environment, session (+ advisory lock)
lib / kernel    shared record helpers, discovery, manifest validation, dispatch
tools           host, check, state, tmp, handbook, identity, memory
areas           .agents/state, tmp, .agents/handbook, .agents/identity, .agents/memory
```

`host` imports the standard library only and knows no workspace record, identity
or tool. `lib` depends on `host`; tools depend on both. No host code knows a tool;
no tool imports another tool's internals.

Every tool is discovered from `tools/<name>/tool.toml`. The kernel skips an
optional tool unless `config.toml [tools.<name>].enabled` is true. `tools/check/`
aggregates every tool's checks and also checks the docs layout, caches, relative
links, protocol/STM pairs and skill packages.

The canonical tool order is derived from the tool manifests:

```text
host, check, state, tmp, handbook, identity, memory
```

1. **Foundation tools** declare `base_order`; they come first, ascending by `base_order`
   (`host` = 10, `check` = 20).
2. **Other required tools** (`optional` false/absent, no `base_order`) follow alphabetically
   (`state`, `tmp`).
3. **Optional tools** (`optional = true`) follow alphabetically (`handbook`, `identity`,
   `memory`).

`base_order` is a unique positive integer reserved for foundation tools; ordinary tools never
declare it, so they insert automatically by name. `optional` controls enablement, not ordering.
The same derived order is used by this table, the `## Tools` tables in README and
[roles.md](roles.md), `spec`, `--help`, and any tool menu or setup choice; where a surface lists
only some tools, their relative canonical order is preserved. `[ids.prefixes]` and
`[tools.<name>]` in `config.toml` follow the same rule; `memory` has no ID prefix, so it is
skipped there. `ARCH-1` checks tool table membership, order and required/optional claims;
`ARCH-2` checks every tool's owner `README.md`; `ARCH-3` checks config table and prefix-group
names and order.

A tool may be a fixed engine plus discovered adapters. The adapter manifest is the extension
point: state protocols, memory kinds and sources, and tmp kinds add capability without a kernel
branch. The first instance of that pattern is [ADR 0003](../decisions/0003-adapter-architecture.md).

State is the first protocol surface; memory is the second. Every tool declares a protocol posture
in `tool.toml` (`protocol = "none" | "protocol.toml" | "protocols"`). A protocol is a stateful
record contract with a paired `stm.md`; kinds, sources and field contracts are adapter contracts,
not protocols. The general rules are in [protocol.md](protocol.md); the surface-specific rules are
in [state-protocol.md](state-protocol.md) and [memory-protocol.md](memory-protocol.md).

## Tools

| Tool | Responsibility | Owner document |
|---|---|---|
| host | Base ports: filesystem, clock, environment, session, advisory lock | [tools/host/README.md](../../tools/host/README.md) |
| check | Aggregate check; docs, cache, protocol/STM and skill contracts | [tools/check/README.md](../../tools/check/README.md) |
| state | State records, session ledger, protocol adapters and views | [tools/state/README.md](../../tools/state/README.md) |
| tmp | Disposable scratch and regenerable caches | [tools/tmp/README.md](../../tools/tmp/README.md) |
| handbook | Optional self-registering local knowledge; single `handbook-page` protocol | [tools/handbook/README.md](../../tools/handbook/README.md) |
| identity | Optional persistent session identity and lease; single `lease` protocol | [tools/identity/README.md](../../tools/identity/README.md) |
| memory | Optional portable semantic memory; single `memory-entry` protocol with kind/source contracts | [tools/memory/README.md](../../tools/memory/README.md) |

The kernel and shared helpers have no tool manifest; their source is
[tools/tools.py](../../tools/tools.py) and [tools/lib.py](../../tools/lib.py).

## Optionality

- `optional = true` in a tool manifest means the kernel skips it unless
  `[tools.<name>].enabled` is true.
- A disabled optional tool contributes no commands and no area.
- Enabling identity also registers its state `succession` protocol; run
  `state fold` and `identity fold` after the change.
- Enabling memory: run `memory index` to create its area and views; session recall checklists
  appear under `.agents/memory/recalls/` with the first `memory search`.

## File classes

| Class | Examples | Tracked | Mutability |
|---|---|---|---|
| authored policy | `README.md`, ADRs, docs | yes | reviewed |
| authored record | state entries, identity cards, lease entries, memory entries, recall checklists, NOTE, ledgers | yes | append or in-place with history |
| generated view | `current.md`, `history.md`, `index.md`, `retired.md` | yes | regenerated by the tool |
| runtime scratch | `tmp/entries`, `tmp/cache`, `tmp/index.md` | no | disposable |
| cache | `tmp/cache/<tool>/` | no | delete freely |

## Cross-cutting contracts

- [AGENTS.md](../../AGENTS.md) — the session-facing workspace contract.
- [explanation/tool-design.md](../explanation/tool-design.md) — why the tool layer
  is shaped this way.
- [reference/host-facts.md](host-facts.md) — the facts a specialization fills.
- [how-to/specialize.md](../how-to/specialize.md) — how to make one instance.
- [state-protocol.md](state-protocol.md) — how a state protocol is declared,
  checked and extended.
- [skills.md](skills.md) — the self-contained skill package contract.
- [../../.agents/skills/state-transition-matrix/SKILL.md](../../.agents/skills/state-transition-matrix/SKILL.md)
  — the matrix method and its file-format resource.
- [docs/README.md](../README.md) — the question-based router for this directory.

`python tools/tools.py check` is the green gate for a checkout; `python tools/tools.py spec` is
the interface listing.
`pytest` is the reference implementation's behavior gate and assumes a pristine template.
