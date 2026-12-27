# System map

This page is the stable map of the workspace: what the layers are, which tools
exist, and where each tool's own documentation lives. It does not repeat command
tables, card schemas or file trees; those belong to the owner document beside the
tool. `python tools/tools.py spec` is the machine-readable capability inventory for commands and
adapters; `python tools/tools.py startup` is the ordered startup contract.

## Root

```text
agent-workspace/
├── AGENTS.md                the checkout-run workspace contract
├── README.md                what the workbench is and how to run it
├── VERSION                  template release tag this checkout is based on
├── config.toml              host, internal identifier, ids, tool enablement/settings
├── docs/                    explanation, reference, how-to, decisions
├── .agents/                 the agent's own areas
│   ├── sessions.md          workspace session registry (check-owned contract; kernel writes)
│   ├── skills/              self-contained method packages
│   ├── handbook/            owner-authored local facts and policies (empty/absent is valid)
│   ├── state/               records of what is true now
│   └── <optional areas>/    created by their owning commands after enabling
├── tools/                   programs, source only
│   ├── tools.py             process entry: resolve checkout root and call the kernel
│   ├── kernel.py            root-bound Kernel, Context, discovery, validation, dispatch, root views
│   ├── lib.py               pure shared record, ID and view helpers
│   ├── host/                foundation tool
│   ├── check/               aggregate check
│   ├── handbook/            required local knowledge tool
│   ├── state/               state tool
│   ├── tmp/                 scratch and cache tool
│   ├── update/              template release status, cached notice with bounded retries and snapshot downloads
│   ├── identity/            optional identity tool
│   └── memory/              optional memory tool
├── tests/                   reference behavior suite: unit, integration, e2e
├── pytest.ini               test configuration; caches under tmp/cache
└── tmp/                     runtime scratch and tool output, gitignored, never backed up
```

The public template seeds no optional area and no handbook content. Handbook is required but
its area may be absent or have zero pages; it appears only when its owner authors or indexes
pages. An optional area appears only after its tool is enabled and its owning command runs;
disabling the tool does not delete an existing area. See [optional-tools.md](optional-tools.md)
and the owner READMEs.

## Layers

```text
host            filesystem, clock, environment, session (+ advisory lock)
lib             pure record, ID and view helpers; session-registry helpers take the host
kernel          root-bound Kernel/Context, discovery, manifest validation, dispatch, root views
tools           discovered from tools/*/tool.toml (current map: the Tools table below)
areas           handbook, state, tmp, and optional tool-owned areas (current map: the Tools table)
```

`host` imports the standard library only and knows no workspace record, identity
or tool. `lib` owns no root, host or ambient state; its root-bound helpers take
`ctx.host`. `kernel` binds one workspace root and passes a `Context` to tools. Tools
use that context and `lib`; no host code knows a tool, and no tool imports another
tool's internals. The runtime contract is in
[`tools/README.md`](../../tools/README.md); the decision is [ADR 0045](../decisions/0045-inject-the-workspace-root-and-run-tests-in-process.md).

Every tool is discovered from `tools/<name>/tool.toml`. The kernel skips an
optional tool unless `config.toml [tools.<name>].enabled` is true. `tools/check/`
aggregates every tool's checks and owns the repository-level contracts no single
tool owns: docs layout, caches, relative links, protocol/STM pairs, skill packages
and the workspace session registry.

The canonical tool order is derived from the tool manifests:

1. **Foundation tools** declare `base_order`; they come first, ascending by `base_order`
   (`host` = 10, `check` = 20).
2. **Other required tools** (`optional` false/absent, no `base_order`) follow alphabetically by
   name.
3. **Optional tools** (`optional = true`) follow alphabetically by name.

`base_order` is a unique positive integer reserved for foundation tools; ordinary tools never
declare it, so they insert automatically by name. `optional` controls enablement, not ordering.
The same derived order is used by this table, the `## Tools` tables in README and
[roles.md](roles.md), `spec`, `--help`, and any tool menu or setup choice; where a surface lists
only some tools, their relative canonical order is preserved. `[ids.prefixes]` and
`[tools.<name>]` in `config.toml` follow the same rule; `memory` has no ID prefix, so it is
skipped there. The current result is the order of the `## Tools` tables and `spec`; adding a
required or optional tool inserts it by name, and a foundation tool declares `base_order`.
`ARCH-1` checks tool table membership, order and required/optional claims; `ARCH-2` checks every
tool's owner `README.md`; `ARCH-3` checks config table and prefix-group names and order;
`ARCH-4` checks the `## Enablement` contract of optional tools.

## Startup order and root views

The kernel exposes two read-only root views in addition to tool commands:

- `python tools/tools.py spec` is the **capability inventory**: enabled tools and commands,
  params, version and root, as JSON. It carries no `startup` array and no `startup_order` field;
  its shape is unchanged by startup order.
- `python tools/tools.py startup` is the **sole ordered startup contract**: it takes no
  arguments, runs no tool command or handler (discovery still imports tool modules and calls
  their `extra_commands(ctx)`), and prints the startup steps in ascending numeric order, with
  the order, copyable command, step summary and owner pointer. A tool command's owner is
  `tools/<name>/README.md#start`; the kernel-owned `spec` step's owner is
  `tools/README.md#start`. Root `--help` still lists tools only; `startup` is a view, not a
  tool.

A static `[[commands]]` entry in `tool.toml` declares `startup_order = <positive integer>`.
Presence is the startup obligation; there is no separate startup flag. Values are unique across
all tool manifests and kernel steps, including disabled optional tools; gaps of 10 are
recommended. `startup_order` is allowed only on static `tool.toml` commands: a dynamic command
from `extra_commands` or a `protocol.toml` command cannot declare it. A boolean, zero/negative
value, required params or `requires_session = true` is rejected. Kernel discovery validates
declarations before dispatch and exits 2 on an invalid or colliding value; `STARTUP-1` checks
the static declaration rules, including protocol manifests and kernel-step collisions. Tools
that load protocol commands through `lib.protocol_commands` fail in discovery first.

`spec` has no manifest, so the kernel owns its startup entry in `KERNEL_STARTUP_STEPS` at order
40, with summary "Show enabled commands for this instance." and owner
`tools/README.md#start`. `check` is a normal root command in `tools/check/tool.toml` at order
30. The current workspace order is:

| Order | Step | Owner |
|---:|---|---|
| 10 | `state read` | `tools/state/README.md#start` |
| 20 | `handbook routes` | `tools/handbook/README.md#start` |
| 30 | `check` | `tools/check/README.md#start` |
| 40 | `spec` | `tools/README.md#start` |
| 50 | `update notice` | `tools/update/README.md#start` |

The explicit order is not canonical tool order and not TOML key order. Every tool declaring a
startup command has a `## Start` section in its owner README, and every kernel-owned startup
step's owner document (currently `tools/README.md`) has one (`STARTUP-2`); the owner document
owns the procedure and failure response. `AGENTS.md` keeps a fixed three-step boot: read the
page and router; run `startup`, read each tool step's owner README `## Start` and the kernel
`spec` step in `tools/README.md`, then carry out the steps in the ascending order shown; use
skills when a task matches. `ROUTE-4` checks that the numbered AGENTS Start step contains
`python tools/tools.py startup` and "ascending order"; `ROUTE-3` (workspace; finding path
`tools/handbook/tool.toml`) checks that the generated startup steps include `handbook routes`.
The decision is
[ADR 0049](../decisions/0049-explicit-startup-order.md). TOML key order inside a table is not
normative; only semantic arrays/tables/config order is, and no field-order rule or check exists.

A tool may be a fixed engine plus discovered adapters. The adapter manifest is the extension
point: state protocols, memory kinds and sources, and tmp kinds add capability without a kernel
branch. The first instance of that pattern is [ADR 0003](../decisions/0003-adapter-architecture.md).

Every tool declares a protocol posture in `tool.toml`
(`protocol = "none" | "protocol.toml" | "protocols"`). A protocol is a stateful record contract
with a paired `stm.md`; kinds, sources and field contracts are adapter contracts, not protocols.
The general rules are in [protocol.md](protocol.md); each protocol-owning tool's surface rules
live in its own reference or owner README (for example [state-protocol.md](state-protocol.md)
and [memory-protocol.md](memory-protocol.md)). A new protocol-owning tool adds its own surface
reference and owner README.

The command line is another cross-cutting interface, not an area. Every stdout and stderr line,
exit code, check finding and summary, label block and version surface follows the
[tool output contract](output-contract.md) (ADR 0047): stdout is the answer, stderr is why
there is no answer, exits 0/1/2/3 mean result, negative verdict, unable to produce a result and
refusal. The kernel writes the root prefix once; tools own their event lines; checks own
findings and summaries; views keep their own layout. User-facing version surfaces print the
`v`-prefixed release tag (`workspace v0.7.0`, `spec.version` `"v0.7.0"`), read through
`lib.root_version(path)`.

## Tools

| Tool | Responsibility | Owner document |
|---|---|---|
| host | Base ports: filesystem, clock, environment, session, advisory lock | [tools/host/README.md](../../tools/host/README.md) |
| check | Aggregate check; docs, cache, protocol/STM, skill, session-registry, startup-contract and AGENTS-boot rules | [tools/check/README.md](../../tools/check/README.md) |
| handbook | Required local facts, policies and files; single `handbook-page` protocol; `handbook routes` is the startup read; empty is valid | [tools/handbook/README.md](../../tools/handbook/README.md) |
| state | State records, protocol adapters and views; reads the session registry for references | [tools/state/README.md](../../tools/state/README.md) |
| tmp | Managed disposable scratch and tool-owned caches/probes | [tools/tmp/README.md](../../tools/tmp/README.md) |
| update | Template release status, success-only cached notice with bounded retries and snapshot downloads; no records or protocol | [tools/update/README.md](../../tools/update/README.md) |
| identity | Optional persona cards and session lease; single `lease` protocol; anonymous until assumed | [tools/identity/README.md](../../tools/identity/README.md) |
| memory | Optional portable semantic memory; single `memory-entry` protocol with kind/source contracts | [tools/memory/README.md](../../tools/memory/README.md) |

The kernel and shared helpers have no tool manifest; their source is
[tools/tools.py](../../tools/tools.py), [tools/kernel.py](../../tools/kernel.py) and
[tools/lib.py](../../tools/lib.py). The workspace-wide
session registry is a cross-area fact: `check` owns its contract and validation, the kernel writes
it, and state, identity, memory and other tools read it for their references. It is not a tool
area, a state record or a generated view; the file `.agents/sessions.md` is its read surface.

## Optionality

- Handbook is required, not optional: its tool, commands and protocol are always discovered. Its
  content is owner-authored, so an absent area or zero pages is valid and setup never creates a
  page. See [tools/handbook/README.md](../../tools/handbook/README.md) and
  [ADR 0043](../decisions/0043-handbook-is-required-and-its-routes-are-read-before-work.md).
- `optional = true` in a tool manifest means the kernel skips it unless
  `[tools.<name>].enabled` is true. Optional enablement is the owner's explicit choice; see
  [optional-tools.md](optional-tools.md).
- A disabled optional tool contributes no commands and no checks; a never-enabled tool has no
  area, and disabling leaves an existing area in place. An area is created by the owning
  command, not by editing `config.toml`.
- Every optional tool's owner README has a `## Enablement` section with Effects, Enable, Verify
  and Disable and roll back. It owns exact folds, indexes, checks, cross-tool registrations and
  disabling effects; start with [start.md](../how-to/start.md) or
  [specialize.md](../how-to/specialize.md).

## File classes

| Class | Examples | Tracked | Mutability |
|---|---|---|---|
| authored policy | `README.md`, ADRs, docs | yes | reviewed |
| authored record | state entries, identity cards, lease entries, memory entries, handbook pages, recall checklists, ledgers, the workspace session registry, other tool-authored records | yes | append or in-place with history |
| generated view | `current.md`, `history.md`, `index.md`, `routes.md`, `retired.md` and other owner-generated views | yes | regenerated by the tool |
| runtime scratch | `tmp/scratch/` (including its `NOTE.md`), `tmp/index.md` | no | disposable |
| tool output | `tmp/cache/<tool>/` — caches, probes, logs | no | tool-owned; delete freely |

Harness-owned runtime temp (for example DSH change snapshots, spill files and sandbox private
temp) is not a workspace file class: it lives outside the checkout and is owned and cleaned by
the harness or OS, never by `tmp` commands. See
[ADR 0044](../decisions/0044-harness-runtime-temp-stays-outside-the-workspace.md).

## Cross-cutting contracts

- [ADR 0049](../decisions/0049-explicit-startup-order.md) — explicit startup order, root views
  and the AGENTS boot.
- [AGENTS.md](../../AGENTS.md) — the session-facing workspace contract.
- [explanation/tool-design.md](../explanation/tool-design.md) — why the tool layer
  is shaped this way.
- [reference/host-facts.md](host-facts.md) — the facts a specialization fills.
- [reference/output-contract.md](output-contract.md) — the CLI interface: streams, exit codes,
  event grammar, structured formats and version display (ADR 0047).
- [tools/update/README.md](../../tools/update/README.md) — release, notice, bounded
  retry/deadline and snapshot contract ([ADR 0048](../decisions/0048-bound-update-retries-with-an-invocation-deadline.md)).
- [how-to/specialize.md](../how-to/specialize.md) — how to make one instance.
- [how-to/start.md](../how-to/start.md) — how an AI assistant guides the one-time setup.
- [reference/optional-tools.md](optional-tools.md) — owner-choice policy and `## Enablement`.
- [state-protocol.md](state-protocol.md) — how a state protocol is declared,
  checked and extended.
- [skills.md](skills.md) — the self-contained skill package contract.
- [../../.agents/skills/state-transition-matrix/SKILL.md](../../.agents/skills/state-transition-matrix/SKILL.md)
  — the matrix method and its file-format resource.
- [docs/README.md](../README.md) — the question-based router for this directory.

`python tools/tools.py check` is the green gate for a checkout; `python tools/tools.py spec` is
the capability inventory and `python tools/tools.py startup` is the ordered startup checklist.
`pytest` is the reference implementation's behavior gate; it normalizes a temporary copy, runs
the root-bound kernel in-process by default, and can run on a configured checkout as well as the
template. The small real-process contract suite keeps the entrypoint honest. See
[ADR 0036](../decisions/0036-pytest-runs-on-a-normalized-reference-copy.md) and
[ADR 0045](../decisions/0045-inject-the-workspace-root-and-run-tests-in-process.md).
